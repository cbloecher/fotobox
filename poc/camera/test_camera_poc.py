import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import camera_poc as poc

DETECTED = "Model                          Port\n-----------------------------------\nCanon EOS 600D                 usb:001,004\n"
TARGET = "Label: Capture Target\nCurrent: Memory card\nChoice: 0 Internal RAM\nChoice: 1 Memory card\n"


class CameraTests(unittest.TestCase):
    def test_select_camera(self):
        self.assertEqual(poc.eos_port(DETECTED), "usb:001,004")

    def test_reject_missing_and_ambiguous(self):
        for text in ("", "Canon EOS 650D usb:001,002",
                     DETECTED + "Canon EOS 600D usb:001,005"):
            with self.subTest(text=text), self.assertRaises(poc.CameraError):
                poc.eos_port(text)

    def test_ram_target(self):
        poc.verify_ram_target(TARGET)
        with self.assertRaises(poc.CameraError):
            poc.verify_ram_target("Choice: 0 Memory card\n")

    def test_missing_gphoto(self):
        with patch.object(poc.subprocess, "run", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(poc.CameraError, "gphoto2 fehlt"):
                poc.run_gphoto(["--auto-detect"])

    def test_timeout(self):
        with patch.object(poc.subprocess, "run",
                          side_effect=subprocess.TimeoutExpired("gphoto2", 60)):
            with self.assertRaisesRegex(poc.CameraError, "Timeout"):
                poc.run_gphoto(["--auto-detect"])

    def test_nonzero(self):
        with patch.object(poc.subprocess, "run", return_value=
                          subprocess.CompletedProcess("gphoto2", 1, "", "USB busy")):
            with self.assertRaisesRegex(poc.CameraError, "USB busy"):
                poc.run_gphoto(["--auto-detect"])

    def test_ram_capture_and_numbering(self):
        calls = []

        def fake(args, *, cwd=None, timeout=60):
            calls.append(args)
            if args == ["--auto-detect"]:
                return DETECTED
            if "--get-config" in args:
                return TARGET
            self.assertIn("--capture-image-and-download", args)
            self.assertIn("capturetarget=Internal RAM", args)
            filename = args[args.index("--filename") + 1].replace("%n.%C", "1.JPG")
            (cwd / filename).write_bytes(b"test image")
            return ""

        with tempfile.TemporaryDirectory() as tmp, patch.object(poc, "run_gphoto", fake), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(poc.main(["--out", tmp, "capture", "--count", "3"]), 0)
            self.assertEqual(len(list(Path(tmp).glob("*/photo-*.JPG"))), 3)
            self.assertEqual(len(calls), 5)

    def test_no_ram_no_capture(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            poc, "run_gphoto", side_effect=[DETECTED, "Choice: 0 Memory card\n"]
        ) as fake, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(poc.main(["--out", tmp, "capture"]), 1)
            self.assertEqual(fake.call_count, 2)
            self.assertFalse(list(Path(tmp).iterdir()))

    def test_missing_download_is_error(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            poc, "run_gphoto", side_effect=[DETECTED, TARGET, ""]
        ), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(poc.main(["--out", tmp, "capture"]), 1)

    def test_live_rejects_partial_file(self):
        def fake(args, *, cwd=None, timeout=60):
            if args == ["--auto-detect"]:
                return DETECTED
            self.assertIn("--capture-movie=3s", args)
            (cwd / "movie.mjpg.part").write_bytes(b"partial")
            return ""

        with tempfile.TemporaryDirectory() as tmp, patch.object(poc, "run_gphoto", fake), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(poc.main(["--out", tmp, "live", "--seconds", "3"]), 1)

    def test_preview_and_live(self):
        for action, filename in [("preview", "preview.jpg"), ("live", "movie.mjpg")]:
            def fake(args, *, cwd=None, timeout=60):
                if args == ["--auto-detect"]:
                    return DETECTED
                if action == "live":
                    self.assertNotIn("--filename", args)
                else:
                    self.assertIn("preview.jpg", args)
                self.assertIn("--capture-preview" if action == "preview" else "--capture-movie=5s", args)
                (cwd / filename).write_bytes(b"test image")
                return ""
            with self.subTest(action=action), tempfile.TemporaryDirectory() as tmp, \
                    patch.object(poc, "run_gphoto", fake), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(poc.main(["--out", tmp, action]), 0)
                self.assertEqual(len(list(Path(tmp).glob("*/" + filename))), 1)


if __name__ == "__main__":
    unittest.main()
