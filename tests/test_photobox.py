"""Offline API, persistence and camera-worker regression tests."""
import io
import xml.etree.ElementTree as ET
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from fastapi.testclient import TestClient
from PIL import Image

from app.fotobox.camera import CameraError, EosCamera, SimCamera
from app.fotobox.controller import Controller, Motion
from app.fotobox.store import Settings, Store
from app.fotobox.web import create_app, qr_svg, validate_public_url

PASSWORD = "only-for-local-tests-123"


def headers(key):
    return {"Authorization": "Bearer " + key}


def wait_for(predicate, timeout=7):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(0.025)
    raise AssertionError("Zeitüberschreitung beim Warten auf Zustand")


class FakeCamera(SimCamera):
    """Can fail on a chosen capture and verifies exclusive calls."""
    def __init__(self):
        super().__init__()
        self.calls = 0
        self.fail_at = None
        self.owner = None
        self.block_capture = None

    def _owner(self):
        ident = threading.get_ident()
        if self.owner is None:
            self.owner = ident
        assert self.owner == ident, "call from non-camera-owner"

    def connect(self):
        self._owner()

    def preview(self):
        self._owner()
        return super().preview()

    def capture(self, directory):
        self._owner()
        self.calls += 1
        if self.block_capture:
            self.block_capture.wait(3)
        if self.calls == self.fail_at:
            raise CameraError("simulated failure")
        return super().capture(directory)


class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.camera = FakeCamera()
        self.store = Store(self.temp.name)
        self.control = Controller(self.store, self.camera, retry_seconds=0.1)
        self.client = TestClient(create_app(self.control, PASSWORD, "http://192.168.4.1:8000"))
        self.client.__enter__()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(self.client.__exit__, None, None, None)
        response = self.client.post("/api/admin/login", json={"password": PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.admin = headers(response.json()["key"])
        self.wait_state("ready")
        self.config(countdown=0, review_seconds=1, series_interval=0, preview_fps=10)

    def wait_state(self, state):
        wait_for(lambda: self.control.status()["state"] == state)

    def state(self):
        response = self.client.get("/api/admin/state", headers=self.admin)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def config(self, **kwargs):
        config = self.state()["settings"]
        config.update(kwargs)
        response = self.client.post("/api/admin/settings", json=config, headers=self.admin)
        self.assertEqual(response.status_code, 200, response.text)

    def kiosk(self):
        return headers(self.state()["kiosk"].split("#")[1])

    def guest(self, role):
        return headers(self.state()[role].split("#")[1])

    def trigger(self, role="kiosk", mode="single"):
        return self.client.post(f"/api/{role}/trigger", json={"mode": mode},
                                headers=self.kiosk() if role == "kiosk" else self.guest(role))

    def test_public_pages_and_authorization(self):
        for page in ("/", "/kiosk", "/admin", "/remote", "/gallery", "/static/common.js"):
            response = self.client.get(page)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(self.client.get("/api/admin/state").status_code, 401)
        self.assertEqual(self.client.get("/api/kiosk/status").status_code, 401)
        self.assertEqual(self.client.get("/api/kiosk/status", headers=headers("bad")).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/state", headers=self.kiosk()).status_code, 401)
        self.assertEqual(self.client.post("/api/remote/trigger", json={"mode": "single"},
                                         headers=self.kiosk()).status_code, 403)
        self.assertEqual(self.client.post("/api/admin/auto", json={"enabled": True},
                                         headers=self.kiosk()).status_code, 401)
        self.assertEqual(self.client.get("/api/preview", params={"key": self.kiosk()["Authorization"][7:]}).status_code, 200)
        self.assertEqual(self.client.post("/api/kiosk/trigger", data="mode=single",
                                         headers=self.kiosk()).status_code, 415)

    def test_single_gallery_qr_and_original_download(self):
        self.config(gallery_enabled=True, download_enabled=True)
        self.assertEqual(self.trigger().status_code, 202)
        self.wait_state("review")
        status = self.client.get("/api/kiosk/status", headers=self.kiosk()).json()
        self.assertEqual(len(status["photos"]), 1)
        result = status["photos"][0]
        self.assertEqual(self.client.get(result["thumb"]).status_code, 200)
        original = self.client.get(result["download"])
        self.assertEqual(original.status_code, 200)
        self.assertIn("attachment", original.headers["content-disposition"])
        with Image.open(io.BytesIO(original.content)) as image:
            self.assertEqual(image.size, (1600, 1200))
        with Image.open(io.BytesIO(self.client.get(result["thumb"]).content)) as image:
            self.assertEqual(image.size, (640, 480))
        qr = self.client.get(result["qr"])
        self.assertEqual(qr.status_code, 200)
        self.assertIn("<svg", qr.text)
        self.assertNotIn("DOCTYPE", qr.text)
        gallery = self.client.get("/api/gallery/photos", headers=self.guest("gallery")).json()
        self.assertEqual(gallery["total"], 1)
        self.assertEqual(gallery["photos"][0]["id"], result["id"])
        self.wait_state("ready")
        self.config(download_enabled=False)
        self.assertEqual(self.client.get(result["download"]).status_code, 403)
        self.assertEqual(self.client.get(result["qr"]).status_code, 403)
        self.assertNotIn("download", self.client.get("/api/gallery/photos", headers=self.guest("gallery")).json()["photos"][0])

    def test_concurrent_triggers_exactly_one_series(self):
        self.config(remote_enabled=True, countdown=1)
        k, r = self.kiosk(), self.guest("remote")
        def send(i):
            return self.client.post("/api/" + ("remote" if i % 2 else "kiosk") + "/trigger",
                                    json={"mode": "series"}, headers=r if i % 2 else k).status_code
        with ThreadPoolExecutor(max_workers=8) as pool:
            codes = list(pool.map(send, range(8)))
        self.assertEqual(codes.count(202), 1)
        self.assertEqual(codes.count(409), 7)
        self.wait_state("review")
        self.assertEqual(self.camera.calls, 3)
        self.assertEqual(len(self.control.status()["photos"]), 3)
        self.assertEqual(len({p["id"] for p in self.control.status()["photos"]}), 3)

    def test_series_partial_failure_no_retry(self):
        self.camera.fail_at = 2
        self.assertEqual(self.trigger(mode="series").status_code, 202)
        wait_for(lambda: self.camera.calls == 2)
        self.wait_state("ready")
        self.assertEqual(self.camera.calls, 2)
        photos, total = self.store.list_photos(self.store.current()["id"])
        self.assertEqual(total, 1)
        self.assertEqual(photos[0]["index"], 1)
        self.assertEqual(len(self.control.status()["photos"]), 1)

    def test_remote_permissions_and_revocation(self):
        self.config(remote_enabled=True, remote_series=False)
        key = self.guest("remote")
        self.assertEqual(self.client.get("/api/remote/status", headers=key).status_code, 200)
        self.assertNotIn("photos", self.client.get("/api/remote/status", headers=key).json())
        self.assertEqual(self.client.get("/api/preview", params={"key": key["Authorization"][7:]}).status_code, 403)
        self.assertEqual(self.trigger("remote", "series").status_code, 403)
        self.assertEqual(self.client.post("/api/admin/rotate/remote", json={}, headers=self.admin).status_code, 200)
        self.assertEqual(self.client.get("/api/remote/status", headers=key).status_code, 403)
        new_key = self.guest("remote")
        self.assertEqual(self.trigger("remote").status_code, 202)
        self.wait_state("review")
        self.wait_state("ready")
        self.config(remote_enabled=False)
        self.assertEqual(self.client.get("/api/remote/status", headers=new_key).status_code, 403)

    def test_events_isolation_and_persistence(self):
        self.config(gallery_enabled=True, download_enabled=True)
        old_id = self.store.current()["id"]
        old_gallery = self.guest("gallery")
        self.assertEqual(self.trigger().status_code, 202)
        self.wait_state("review")
        old_photo = self.client.get("/api/kiosk/status", headers=self.kiosk()).json()["photos"][0]
        rejected = self.client.post("/api/admin/events", json={"name": "Too early"}, headers=self.admin)
        self.assertEqual(rejected.status_code, 409)
        self.wait_state("ready")
        new = self.client.post("/api/admin/events", json={"name": "Geburtstag"}, headers=self.admin)
        self.assertEqual(new.status_code, 200)
        self.assertNotEqual(new.json()["id"], old_id)
        self.assertEqual(self.client.get("/api/gallery/photos", headers=old_gallery).status_code, 403)
        self.assertEqual(self.client.get(old_photo["download"]).status_code, 403)
        self.assertEqual(Store(self.temp.name).current()["name"], "Geburtstag")
        self.assertEqual(self.store.list_photos(old_id)[1], 1)
        self.assertEqual(self.store.list_photos(new.json()["id"])[1], 0)
        self.assertEqual(self.client.post(f"/api/admin/events/{old_id}/select", json={}, headers=self.admin).status_code, 200)
        self.assertEqual(self.client.get(old_photo["download"]).status_code, 200)

    def test_invalid_settings_and_login(self):
        settings = self.state()["settings"]
        settings["series_count"] = 100
        self.assertEqual(self.client.post("/api/admin/settings", json=settings, headers=self.admin).status_code, 422)
        self.assertEqual(self.client.post("/api/admin/login", json={"password": "no"}).status_code, 401)
        self.assertEqual(self.client.post("/api/admin/logout", json={}, headers=self.admin).status_code, 200)
        self.assertEqual(self.client.get("/api/admin/state", headers=self.admin).status_code, 401)

    def test_automatic_countdown_stop_and_manual_exclusion(self):
        self.config(countdown=3, motion_duration=0.0)
        self.assertEqual(self.client.post("/api/admin/auto", json={"enabled": True}, headers=self.admin).status_code, 200)
        self.assertEqual(self.trigger().status_code, 409)
        # Drive the detector deterministically through quiet and moving frames.
        quiet = Image.new("RGB", (640, 480), "black")
        moving = Image.new("RGB", (640, 480), "white")
        with self.control.condition:
            self.control.motion.reset()
            self.control._publish_frame(quiet, b"x")
            self.control._publish_frame(quiet, b"x")
            self.control._publish_frame(moving, b"x")
        self.wait_state("countdown")
        self.assertEqual(self.client.post("/api/admin/auto", json={"enabled": False}, headers=self.admin).status_code, 200)
        self.wait_state("ready")
        self.assertEqual(self.camera.calls, 0)
        self.assertFalse(self.control.status()["auto"])

    def test_auto_stop_during_transfer_preserves_first_only(self):
        self.config(auto_series=True, motion_duration=0.0)
        self.camera.block_capture = threading.Event()
        self.addCleanup(self.camera.block_capture.set)
        self.assertEqual(self.client.post("/api/admin/auto", json={"enabled": True}, headers=self.admin).status_code, 200)
        with self.control.condition:
            quiet = Image.new("RGB", (640, 480), "black")
            self.control.motion.reset()
            self.control._publish_frame(quiet, b"x")
            self.control._publish_frame(quiet, b"x")
            self.control._publish_frame(Image.new("RGB", (640, 480), "white"), b"x")
        wait_for(lambda: self.camera.calls == 1)
        self.assertEqual(self.client.post("/api/admin/auto", json={"enabled": False}, headers=self.admin).status_code, 200)
        self.camera.block_capture.set()
        self.wait_state("review")
        self.wait_state("ready")
        self.assertEqual(self.camera.calls, 1)
        self.assertEqual(len(self.control.status()["photos"]), 1)


class ComponentTests(unittest.TestCase):
    def test_motion_requires_quiet_duration_and_cooldown(self):
        detector, settings = Motion(), Settings(motion_duration=0.5)
        black, white = Image.new("L", (80, 60), 0), Image.new("L", (80, 60), 255)
        self.assertFalse(detector.observe(black, 0, settings, True))
        self.assertFalse(detector.observe(white, 0.1, settings, True))
        self.assertFalse(detector.observe(white, 0.2, settings, True))
        self.assertFalse(detector.observe(black, 0.3, settings, True))
        self.assertFalse(detector.observe(white, 0.6, settings, True))
        self.assertTrue(detector.observe(black, 0.9, settings, True))
        self.assertFalse(detector.observe(white, 1, settings, False))
        self.assertFalse(detector.observe(black, 2, settings, True))
        self.assertFalse(detector.observe(black, 2.1, settings, True))

    def test_invalid_jpeg_never_published_recovery_preserved(self):
        with tempfile.TemporaryDirectory() as root:
            store = Store(root)
            eid = store.current()["id"]
            def bad(directory):
                path = directory / "capture-1.jpg"
                path.write_bytes(b"partial")
                return path
            with self.assertRaises(Exception):
                store.save_photo(eid, "job", 1, "kiosk", bad)
            self.assertEqual(store.list_photos(eid)[1], 0)
            self.assertEqual(len(list(store.event_directory(eid).glob(".failed-*"))), 1)

    def test_eos_reuses_session_for_preview_capture_and_preview(self):
        gp = Mock()
        gp.Camera.autodetect.return_value = [("Canon EOS 600D", "usb:001,004")]
        gp.PortInfoList.return_value = MagicMock()
        gp.CameraAbilitiesList.return_value = MagicMock()
        camera = gp.Camera.return_value
        widgets = {name: Mock() for name in ("capturetarget", "viewfinder", "drivemode")}
        widgets["capturetarget"].get_choices.return_value = ["Internal RAM"]
        widgets["viewfinder"].get_value.return_value = 0
        widgets["drivemode"].get_value.return_value = "Single"
        camera.get_single_config.side_effect = widgets.__getitem__
        camera.capture_preview.return_value.get_data_and_size.return_value = b"preview"
        camera.capture.return_value.name = "photo.JPG"
        camera.file_get.return_value.save.side_effect = lambda name: Path(name).write_bytes(b"jpeg")

        real = EosCamera()
        with tempfile.TemporaryDirectory() as root, patch.dict("sys.modules", {"gphoto2": gp}):
            real.connect()
            self.assertEqual(real.preview(), b"preview")
            self.assertEqual(real.preview(), b"preview")
            self.assertEqual(real.capture(Path(root)).read_bytes(), b"jpeg")
            self.assertEqual(real.preview(), b"preview")
            real.close()

        camera.init.assert_called_once()
        camera.exit.assert_called_once()
        camera.capture.assert_called_once_with(gp.GP_CAPTURE_IMAGE)
        self.assertEqual([call.args[0] for call in widgets["viewfinder"].set_value.call_args_list],
                         [1, 0, 1, 0])
        widgets["capturetarget"].set_value.assert_called_once_with("Internal RAM")

    def test_qr_and_url(self):
        svg = qr_svg("http://192.168.4.1:8000/remote#example")
        self.assertNotIn("DOCTYPE", svg)
        self.assertNotIn("style=", svg)
        root = ET.fromstring(svg)
        ns = {"s": "http://www.w3.org/2000/svg"}
        extent = int(root.attrib["viewBox"].split()[-1])
        self.assertEqual(root.find("s:rect", ns).attrib["fill"], "#fff")
        self.assertIn("M4 4h1v1h-1z", root.find("s:path", ns).attrib["d"])
        self.assertGreater(extent, 21 + 8)
        self.assertEqual(validate_public_url("http://127.0.0.1:8000/"), "http://127.0.0.1:8000")
        for value in ("https://user:pass@example.org", "ftp://example.org", "http://example.org/path"):
            with self.assertRaises(ValueError):
                validate_public_url(value)


if __name__ == "__main__":
    unittest.main()
