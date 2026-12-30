"""Event metadata and published photo directories, independent of HTTP/UI."""
import json
import os
import re
import secrets
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageOps
from pydantic import BaseModel, ConfigDict, Field

ID_RE = re.compile(r"^[0-9a-f]{32}$")


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    countdown: int = Field(default=3, ge=0, le=15)
    review_seconds: int = Field(default=6, ge=1, le=30)
    series_count: int = Field(default=3, ge=2, le=8)
    series_interval: int = Field(default=2, ge=0, le=15)
    preview_fps: int = Field(default=3, ge=1, le=10)
    beep: bool = False
    remote_enabled: bool = False
    remote_series: bool = True
    gallery_enabled: bool = False
    download_enabled: bool = False
    motion_percent: int = Field(default=6, ge=1, le=80)
    motion_pixel_delta: int = Field(default=25, ge=5, le=100)
    motion_duration: float = Field(default=0.5, ge=0, le=10)
    motion_cooldown: int = Field(default=15, ge=2, le=300)
    auto_series: bool = False


def token():
    return secrets.token_urlsafe(24)


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, value):
    """Same-directory write then replace; never publish partial JSON."""
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=".pending-", delete=False) as handle:
        temp = Path(handle.name)
        try:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


class Store:
    """Metadata changes are serialized by the controller; photos publish atomically."""
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.events_dir = self.root / "events"
        self.events_dir.mkdir(exist_ok=True, mode=0o700)
        self.state_path = self.root / "settings.json"
        if self.state_path.exists():
            self.state = json.loads(self.state_path.read_text(encoding="utf-8"))
            self._validate()
        else:
            event = self.new_event("Meine Feier")
            self.state = {"version": 1, "terminal_token": token(), "current": event["id"],
                          "events": {event["id"]: event}}
            atomic_json(self.state_path, self.state)

    @staticmethod
    def new_event(name):
        return {"id": uuid.uuid4().hex, "name": name, "created_at": now_iso(),
                "settings": Settings().model_dump(), "remote_token": token(),
                "gallery_token": token(), "download_token": token()}

    def _validate(self):
        if self.state["version"] != 1 or self.state["current"] not in self.state["events"]:
            raise ValueError("Ungültige Fotobox-Datenversion/Veranstaltung.")
        if not isinstance(self.state["terminal_token"], str) or not self.state["terminal_token"]:
            raise ValueError("Ungültiger Terminal-Schlüssel.")
        for event_id, event in self.state["events"].items():
            if not ID_RE.fullmatch(event_id) or event["id"] != event_id:
                raise ValueError("Ungültige Veranstaltungs-ID.")
            Settings.model_validate(event["settings"])
            for key in ("remote_token", "gallery_token", "download_token"):
                if not isinstance(event[key], str) or not event[key]:
                    raise ValueError("Ungültiger Veranstaltungsschlüssel.")

    def update(self, state):
        atomic_json(self.state_path, state)
        self.state = state

    def current(self):
        return self.state["events"][self.state["current"]]

    def event_directory(self, event_id):
        if not ID_RE.fullmatch(event_id):
            raise ValueError("Ungültige Veranstaltungs-ID.")
        return self.events_dir / event_id

    def save_photo(self, event_id, job_id, index, source, capture):
        event_dir = self.event_directory(event_id)
        event_dir.mkdir(exist_ok=True, mode=0o700)
        photo_id = uuid.uuid4().hex
        # The staging directory lives on the same filesystem as the final one.
        # It is invisible to the gallery, including after an interrupted process.
        pending = Path(tempfile.mkdtemp(prefix=".pending-", dir=event_dir))
        try:
            raw = capture(pending)
            if raw.parent != pending or not raw.is_file():
                raise ValueError("Kamera hat kein JPEG im Aufnahmeverzeichnis erzeugt.")
            original = pending / "original.jpg"
            if raw != original:
                raw.replace(original)
            with Image.open(original) as image:
                if image.format != "JPEG":
                    raise ValueError("Kameradatei ist kein JPEG.")
                image.verify()
            with Image.open(original) as image:
                # Decode all pixels before declaring transfer successful.
                image.load()
                thumb = ImageOps.exif_transpose(image)
                thumb.thumbnail((640, 480))
                thumb.convert("RGB").save(pending / "thumb.jpg", "JPEG", quality=82)
            record = {"id": photo_id, "event_id": event_id, "job_id": job_id,
                      "index": index, "source": source, "created_at": now_iso(),
                      "bytes": original.stat().st_size}
            atomic_json(pending / "photo.json", record)
            os.replace(pending, event_dir / photo_id)
            return record
        except Exception:
            # Preserve material actually received (including a partial JPEG)
            # for local recovery; never expose it through the gallery.
            if pending.exists() and any(p.is_file() and p.stat().st_size for p in pending.iterdir()):
                os.replace(pending, event_dir / (".failed-" + photo_id))
            raise
        finally:
            if pending.exists():
                shutil.rmtree(pending)

    def photo_dir(self, event_id, photo_id):
        if not ID_RE.fullmatch(photo_id):
            return None
        path = self.event_directory(event_id) / photo_id
        if (path / "photo.json").is_file() and (path / "original.jpg").is_file() and (path / "thumb.jpg").is_file():
            return path
        return None

    def list_photos(self, event_id, offset=0, limit=30):
        event_dir = self.event_directory(event_id)
        if not event_dir.exists():
            return [], 0
        paths = []
        for path in event_dir.iterdir():
            if self.photo_dir(event_id, path.name):
                paths.append(path)
        # Published directories are immutable. mtime ordering is stable between calls
        # when no new photos arrive; clients can refresh from page 1.
        paths.sort(key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)
        return [json.loads((p / "photo.json").read_text(encoding="utf-8"))
                for p in paths[offset:offset + limit]], len(paths)
