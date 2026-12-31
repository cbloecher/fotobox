"""One worker owns the camera; all clients share one admission/state machine."""
import copy
import hmac
import io
import logging
import threading
import time
import uuid
from dataclasses import dataclass, field

from PIL import Image, ImageChops, ImageOps

from .store import Settings, token

LOG = logging.getLogger(__name__)


def same(a, b):
    return isinstance(a, str) and isinstance(b, str) and hmac.compare_digest(a.encode(), b.encode())


class Conflict(RuntimeError):
    pass


class Forbidden(RuntimeError):
    pass


class Motion:
    """Compare small grayscale frames; trigger on sustained changed pixels."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = None
        self.since = None
        self.needs_quiet = True

    def observe(self, frame, now, settings, eligible):
        gray = frame.convert("L").resize((80, 60), Image.Resampling.BILINEAR)
        before, self.previous = self.previous, gray
        if before is None:
            return False
        histogram = ImageChops.difference(before, gray).histogram()
        changed = 100 * sum(histogram[settings.motion_pixel_delta:]) / (80 * 60)
        moving = changed >= settings.motion_percent
        if not eligible:
            self.since = None
            self.needs_quiet = True
            return False
        if not moving:
            self.needs_quiet = False
            self.since = None
            return False
        if self.needs_quiet:
            return False
        if self.since is None:
            self.since = now
        if now - self.since >= settings.motion_duration:
            self.needs_quiet = True
            self.since = None
            return True
        return False


@dataclass
class Job:
    event_id: str
    source: str
    mode: str
    settings: Settings
    count: int
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    photos: list = field(default_factory=list)
    cancel: bool = False


class Controller:
    def __init__(self, store, camera, retry_seconds=3.0):
        self.store, self.camera = store, camera
        self.retry_seconds = retry_seconds
        self.condition = threading.Condition(threading.RLock())
        self.thread = None
        self.stopping = False
        self.state = "connecting"
        self.message = "Kamera wird verbunden."
        self.frame = None
        self.frame_seq = 0
        self.next_preview = 0.0
        self.next_probe = 0.0
        self.deadline = 0.0
        self.job = None
        self.result = []
        self.auto = False
        self.auto_after = 0.0
        self.motion = Motion()

    def start(self):
        with self.condition:
            if self.thread is not None:
                raise RuntimeError("Kamera-Worker bereits gestartet.")
            self.thread = threading.Thread(target=self._loop, name="camera-owner", daemon=True)
            self.thread.start()

    def stop(self):
        with self.condition:
            self.stopping = True
            self.auto = False
            self.condition.notify_all()
        if self.thread:
            self.thread.join(timeout=100)

    def settings(self):
        return Settings.model_validate(self.store.current()["settings"])

    def authorize(self, role, key):
        """Must be called while holding condition, with operation in same lock."""
        event = self.store.current()
        settings = self.settings()
        if role == "kiosk" and same(key, self.store.state["terminal_token"]):
            return
        if role == "remote" and settings.remote_enabled and same(key, event["remote_token"]):
            return
        if role == "gallery" and settings.gallery_enabled and same(key, event["gallery_token"]):
            return
        raise Forbidden("Zugriff nicht freigegeben oder Schlüssel ungültig.")

    def authorize_download(self, event_id, key):
        event = self.store.current()
        if (event_id != event["id"] or not self.settings().download_enabled
                or not same(key, event["download_token"])):
            raise Forbidden("Download nicht freigegeben.")

    def _begin(self, source, mode, now):
        settings = self.settings()
        count = settings.series_count if mode == "series" else 1
        self.job = Job(self.store.current()["id"], source, mode, settings, count)
        self.result = []
        self.state = "countdown"
        self.message = "Mach dich bereit!"
        self.deadline = now + settings.countdown
        self.condition.notify_all()
        return self.job.id

    def trigger(self, role, key, mode):
        with self.condition:
            self.authorize(role, key)
            if role not in ("kiosk", "remote"):
                raise Forbidden("Dieser Zugriff darf nicht auslösen.")
            if mode not in ("single", "series"):
                raise Conflict("Unbekannter Aufnahmemodus.")
            if role == "remote" and mode == "series" and not self.settings().remote_series:
                raise Forbidden("Serienaufnahme per Handy ist nicht freigegeben.")
            if self.stopping or self.state != "ready" or self.job or self.auto:
                raise Conflict("Fotobox beschäftigt oder Automatik aktiv.")
            return self._begin(role, mode, time.monotonic())

    def status(self, role=None, key=None):
        with self.condition:
            if role:
                self.authorize(role, key)
            settings = self.settings()
            event = self.store.current()
            job = self.job
            # Return copies, never the mutable event or Job.
            data = {
                "state": self.state, "message": self.message if role != "remote" else (
                    "Fotobox nicht bereit." if self.state in ("offline", "connecting") else self.message),
                "event_name": event["name"], "event_id": event["id"],
                "simulated": self.camera.simulated, "auto": self.auto, "frame_seq": self.frame_seq,
                "has_frame": self.frame is not None,
                "remaining": max(0, self.deadline - time.monotonic())
                    if self.state in ("countdown", "between") else 0,
                "index": min(len(job.photos) + 1, job.count) if job else 0,
                "total": job.count if job else 0,
                "job_id": job.id if job else None,
                "mode": job.mode if job else None,
                "can_trigger": self.state == "ready" and not self.auto and not self.stopping,
                "can_series": role != "remote" or settings.remote_series,
                "beep": settings.beep, "preview_fps": settings.preview_fps,
                "series_count": settings.series_count,
            }
            if role != "remote":
                data["photos"] = copy.deepcopy(self.result)
                data["download_enabled"] = settings.download_enabled
                data["gallery_enabled"] = settings.gallery_enabled
                data["remote_enabled"] = settings.remote_enabled
            return data

    def _idle_config(self):
        if self.job or self.state in ("countdown", "between", "capturing", "review"):
            raise Conflict("Änderung erst nach Abschluss der Aufnahme möglich.")
        if self.auto:
            raise Conflict("Automatik zuerst stoppen.")

    def update_settings(self, settings):
        with self.condition:
            self._idle_config()
            state = copy.deepcopy(self.store.state)
            state["events"][state["current"]]["settings"] = settings.model_dump()
            self.store.update(state)
            self.motion.reset()
            self.condition.notify_all()

    def create_event(self, name):
        with self.condition:
            self._idle_config()
            state = copy.deepcopy(self.store.state)
            event = self.store.new_event(name)
            state["events"][event["id"]] = event
            state["current"] = event["id"]
            self.store.update(state)
            self._reset_event()
            return event["id"]

    def select_event(self, event_id):
        with self.condition:
            self._idle_config()
            if event_id not in self.store.state["events"]:
                raise KeyError("Veranstaltung nicht gefunden.")
            state = copy.deepcopy(self.store.state)
            state["current"] = event_id
            self.store.update(state)
            self._reset_event()

    def _reset_event(self):
        self.result = []
        self.auto = False
        self.motion.reset()
        self.condition.notify_all()

    def rotate(self, scope):
        with self.condition:
            state = copy.deepcopy(self.store.state)
            if scope == "kiosk":
                state["terminal_token"] = token()
            else:
                state["events"][state["current"]][scope + "_token"] = token()
            self.store.update(state)

    def set_auto(self, enabled):
        with self.condition:
            if enabled:
                if self.auto:
                    return
                if self.state != "ready" or self.job:
                    raise Conflict("Automatik nur bei aufnahmebereiter Kamera aktivieren.")
                self.auto = True
                self.motion.reset()
                self.auto_after = 0.0
                self.message = "Automatik aktiv – Bewegungserkennung."
            else:
                self.auto = False
                self.motion.reset()
                if self.job and self.job.source == "auto":
                    self.job.cancel = True
                    if self.state in ("countdown", "between"):
                        self._finish(time.monotonic(), cancelled=True)
                    elif self.state == "capturing":
                        self.message = "Automatik gestoppt – laufende Übertragung wird abgeschlossen."
                elif self.state == "ready":
                    self.message = "Bereit für dein Foto."
            self.condition.notify_all()

    def _finish(self, now, cancelled=False):
        job = self.job
        if job:
            self.result = list(job.photos)
            if job.source == "auto":
                self.auto_after = now + job.settings.motion_cooldown
                self.motion.reset()
        self.message = "Aufnahme gestoppt." if cancelled else "Fertig! Dein Foto ist gespeichert."
        if job and job.photos:
            self.state = "review"
            self.deadline = now + job.settings.review_seconds
        else:
            self.job = None
            self.state = "ready"
        self.condition.notify_all()

    def _fail(self, error):
        with self.condition:
            LOG.warning("Kamera-/Aufnahmefehler (%s): %s", type(error).__name__, error)
            if self.job:
                self.result = list(self.job.photos)
            self.job = None
            self.frame = None
            self.frame_seq += 1
            self.state = "offline"
            self.auto = False
            self.motion.reset()
            self.message = "Kamera/Transfer nicht bereit – Wiederverbindung läuft. Keine erneute Auslösung."
            self.next_probe = time.monotonic() + self.retry_seconds
            self.condition.notify_all()

    @staticmethod
    def _preview(raw):
        with Image.open(io.BytesIO(raw)) as image:
            frame = ImageOps.exif_transpose(image).convert("RGB")
            frame.thumbnail((640, 480))
        out = io.BytesIO()
        frame.save(out, "JPEG", quality=76)
        return frame, out.getvalue()

    def _publish_frame(self, frame, jpeg, *, connected=False):
        with self.condition:
            if self.stopping:
                return
            self.frame = jpeg
            self.frame_seq += 1
            now = time.monotonic()
            settings = self.settings()
            self.next_preview = now + 1.0 / settings.preview_fps
            if connected:
                self.state = "ready"
                self.message = ("Teilaufnahme gespeichert. Vorhandene Bilder in der Galerie."
                                if self.result else "Bereit für dein Foto.")
            if self.auto:
                eligible = self.state == "ready" and not self.job and now >= self.auto_after
                if self.motion.observe(frame, now, settings, eligible):
                    self._begin("auto", "series" if settings.auto_series else "single", now)
            self.condition.notify_all()

    def _close_camera(self):
        try:
            self.camera.close()
        except Exception as exc:
            LOG.warning("Kamera konnte nicht sauber getrennt werden (%s).", type(exc).__name__)

    def _loop(self):
        try:
            self._run_camera()
        finally:
            self._close_camera()

    def _run_camera(self):
        while True:
            job = None
            with self.condition:
                if self.stopping:
                    return
                now = time.monotonic()
                if self.state in ("connecting", "offline") and now >= self.next_probe:
                    self.state = "connecting"
                    action = "connect"
                elif self.state in ("countdown", "between") and now >= self.deadline:
                    job = self.job
                    self.state = "capturing"
                    self.message = "Foto wird aufgenommen und übertragen …"
                    action = "capture"
                elif self.state == "review" and now >= self.deadline:
                    self.job = None
                    self.state = "ready"
                    self.message = "Automatik aktiv – Bewegungserkennung." if self.auto else "Bereit für dein Foto."
                    self.condition.notify_all()
                    continue
                elif self.state in ("ready", "countdown", "review") and now >= self.next_preview:
                    action = "preview"
                else:
                    # No camera I/O or image decoding while holding the lock.
                    self.condition.wait(0.10)
                    continue
            try:
                if action == "connect":
                    self.camera.connect()
                    self._publish_frame(*self._preview(self.camera.preview()), connected=True)
                elif action == "preview":
                    self._publish_frame(*self._preview(self.camera.preview()))
                else:
                    record = self.store.save_photo(job.event_id, job.id, len(job.photos) + 1,
                                                   job.source, self.camera.capture)
                    with self.condition:
                        job.photos.append(record)
                        self.result = list(job.photos)
                        now = time.monotonic()
                        if job.cancel or self.stopping or len(job.photos) >= job.count:
                            self._finish(now, cancelled=job.cancel)
                        else:
                            self.state = "between"
                            self.message = "Nächstes Foto gleich …"
                            self.deadline = now + job.settings.series_interval
                            self.condition.notify_all()
            except Exception as exc:
                self._close_camera()
                self._fail(exc)
