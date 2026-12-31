"""HTTP boundary; scoped guest capabilities, no cloud or external assets."""
import base64
import re
import secrets
import threading
import time
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel

from .controller import Conflict, Controller, Forbidden, same
from .store import Settings

STATIC = Path(__file__).parent / "static"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Trigger(StrictModel):
    mode: Literal["single", "series"]


class Login(StrictModel):
    password: str = Field(max_length=256)


class EventName(StrictModel):
    name: str = Field(min_length=1, max_length=80)


class Auto(StrictModel):
    enabled: bool


def key_from_header(authorization):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Zugangsschlüssel fehlt.")
    return authorization[7:]


def validate_public_url(url):
    parsed = urlsplit(url)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username or parsed.password or parsed.path not in ("", "/")
            or parsed.query or parsed.fragment or any(c.isspace() for c in url)):
        raise ValueError("Public URL muss eine HTTP(S)-Basisadresse ohne Pfad, Zugangsdaten oder Query sein.")
    # Accessing port also rejects malformed port values.
    _ = parsed.port
    return url.rstrip("/")


def qr_svg(value):
    """Render the library's QR matrix without inline CSS or external resources.
    Four white modules of quiet zone, integer module coordinates, crisp edges.
    """
    code = QRCode(None, QRErrorCorrectLevel.M)
    code.addData(value)
    code.make()
    size = code.getModuleCount()
    extent = size + 8
    modules = []
    for row in range(size):
        for column in range(size):
            if code.isDark(row, column):
                modules.append(f"M{column + 4} {row + 4}h1v1h-1z")
    path = "".join(modules)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" '
            f'viewBox="0 0 {extent} {extent}" shape-rendering="crispEdges">'
            f'<rect width="{extent}" height="{extent}" fill="#fff"/>'
            f'<path fill="#000" d="{path}"/></svg>')


class AdminSessions:
    def __init__(self, password, min_password_length=12):
        if len(password) < min_password_length:
            raise ValueError(f"PHOTOBOX_ADMIN_PASSWORD muss mindestens {min_password_length} Zeichen lang sein.")
        self.password = password
        self.lock = threading.Lock()
        self.sessions = {}
        # Global bounded failure window protects the small local server.
        self.failures = deque()

    def login(self, password):
        with self.lock:
            now = time.monotonic()
            while self.failures and now - self.failures[0] > 60:
                self.failures.popleft()
            if len(self.failures) >= 8:
                raise HTTPException(429, "Zu viele Fehlversuche, bitte eine Minute warten.")
            if not same(self.password, password):
                self.failures.append(now)
                raise HTTPException(401, "Passwort ungültig.")
            self.sessions = {key: until for key, until in self.sessions.items() if until > now}
            if len(self.sessions) >= 32:
                self.sessions.pop(next(iter(self.sessions)))
            key = secrets.token_urlsafe(32)
            self.sessions[key] = now + 12 * 3600
            return key

    def require(self, header):
        key = key_from_header(header)
        with self.lock:
            if self.sessions.get(key, 0) <= time.monotonic():
                self.sessions.pop(key, None)
                raise HTTPException(401, "Admin-Anmeldung erforderlich.")
        return key

    def logout(self, header):
        key = self.require(header)
        with self.lock:
            self.sessions.pop(key, None)


def create_app(controller: Controller, admin_password: str, public_url: str, *,
               min_password_length: int = 12, wifi: tuple[str, str] | None = None):
    public_url = validate_public_url(public_url)
    admin = AdminSessions(admin_password, min_password_length)

    @asynccontextmanager
    async def lifespan(_app):
        controller.start()
        try:
            yield
        finally:
            controller.stop()

    app = FastAPI(title="Fotobox", docs_url=None, redoc_url=None, openapi_url=None,
                  lifespan=lifespan)

    @app.middleware("http")
    async def policy(request: Request, call_next):
        # APIs only accept JSON for state-changing requests; the Authorization
        # header is never ambient/cookie-based. No CORS or external scripts.
        if request.method == "POST" and request.url.path.startswith("/api/"):
            media = request.headers.get("content-type", "").split(";")[0].strip().lower()
            if media != "application/json":
                return JSONResponse({"detail": "JSON erforderlich."}, status_code=415)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        return response

    @app.exception_handler(Conflict)
    async def conflict(_request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @app.exception_handler(Forbidden)
    async def forbidden(_request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=403)

    @app.exception_handler(KeyError)
    async def missing(_request, _exc):
        return JSONResponse({"detail": "Nicht gefunden."}, status_code=404)

    def download_path(event, photo_id):
        return f"/download/{event['id']}/{photo_id}/{event['download_token']}"

    def share_qr(kind, event):
        return f"/qr/share/{kind}/{event['id']}/{event[kind + '_token']}"

    def photo_view(record, event, role, key, settings):
        photo_id = record["id"]
        result = {k: record[k] for k in ("id", "created_at", "index", "source")}
        result["thumb"] = f"/thumb/{role}/{event['id']}/{photo_id}/{key}"
        if settings.download_enabled:
            result["download"] = download_path(event, photo_id)
            result["qr"] = f"/qr/photo/{event['id']}/{photo_id}/{event['download_token']}"
        return result

    @app.get("/")
    @app.get("/kiosk")
    def kiosk_page():
        return FileResponse(STATIC / "kiosk.html")

    @app.get("/remote")
    def remote_page():
        return FileResponse(STATIC / "remote.html")

    @app.get("/gallery")
    def gallery_page():
        return FileResponse(STATIC / "gallery.html")

    @app.get("/admin")
    def admin_page():
        return FileResponse(STATIC / "admin.html")

    @app.get("/api/{role}/status")
    def status(role: Literal["kiosk", "remote"], authorization: str | None = Header(default=None)):
        key = key_from_header(authorization)
        with controller.condition:
            data = controller.status(role, key)
            if role == "kiosk":
                event = controller.store.current()
                settings = controller.settings()
                data["photos"] = [
                    photo_view(p, event, role, key, settings) for p in data["photos"]
                    if p["event_id"] == event["id"]
                ]
                if settings.gallery_enabled:
                    data["gallery_url"] = f"/gallery#{event['gallery_token']}"
                    data["gallery_qr"] = share_qr("gallery", event)
                if settings.remote_enabled:
                    data["remote_qr"] = share_qr("remote", event)
            return data

    @app.post("/api/{role}/trigger", status_code=202)
    def trigger(role: Literal["kiosk", "remote"], body: Trigger,
                authorization: str | None = Header(default=None)):
        return {"job_id": controller.trigger(role, key_from_header(authorization), body.mode)}

    @app.get("/api/preview")
    def preview(key: str = Query(max_length=100)):
        with controller.condition:
            controller.authorize("kiosk", key)
            frame = controller.frame
        if not frame:
            raise HTTPException(404, "Kein Livebild vorhanden.")
        return Response(frame, media_type="image/jpeg")

    @app.get("/api/gallery/photos")
    def gallery(offset: int = Query(default=0, ge=0), limit: int = Query(default=24, ge=1, le=60),
                authorization: str | None = Header(default=None)):
        key = key_from_header(authorization)
        with controller.condition:
            controller.authorize("gallery", key)
            event = controller.store.current()
            settings = controller.settings()
            records, total = controller.store.list_photos(event["id"], offset, limit)
            return {"event_name": event["name"], "total": total,
                    "photos": [photo_view(p, event, "gallery", key, settings) for p in records]}

    @app.get("/thumb/{role}/{event_id}/{photo_id}/{key}")
    def thumb(role: Literal["gallery", "kiosk"], event_id: str, photo_id: str, key: str):
        with controller.condition:
            controller.authorize(role, key)
            if event_id != controller.store.current()["id"]:
                raise Forbidden("Veranstaltung nicht aktiv.")
            path = controller.store.photo_dir(event_id, photo_id)
        if not path:
            raise HTTPException(404, "Foto nicht gefunden.")
        return FileResponse(path / "thumb.jpg", media_type="image/jpeg")

    @app.get("/download/{event_id}/{photo_id}/{key}")
    def download(event_id: str, photo_id: str, key: str):
        with controller.condition:
            controller.authorize_download(event_id, key)
            path = controller.store.photo_dir(event_id, photo_id)
        if not path:
            raise HTTPException(404, "Foto nicht gefunden.")
        return FileResponse(path / "original.jpg", media_type="image/jpeg",
                            filename=f"fotobox-{photo_id}.jpg")

    @app.get("/qr/photo/{event_id}/{photo_id}/{key}")
    def photo_qr(event_id: str, photo_id: str, key: str):
        with controller.condition:
            controller.authorize_download(event_id, key)
            if not controller.store.photo_dir(event_id, photo_id):
                raise HTTPException(404, "Foto nicht gefunden.")
        url = public_url + f"/download/{event_id}/{photo_id}/{key}"
        return Response(qr_svg(url), media_type="image/svg+xml")

    @app.get("/qr/share/{kind}/{event_id}/{key}")
    def group_qr(kind: Literal["remote", "gallery"], event_id: str, key: str):
        with controller.condition:
            controller.authorize(kind, key)
            if controller.store.current()["id"] != event_id:
                raise Forbidden("Veranstaltung nicht aktiv.")
        return Response(qr_svg(public_url + f"/{kind}#{key}"), media_type="image/svg+xml")

    @app.post("/api/admin/login")
    def login(body: Login):
        return {"key": admin.login(body.password)}

    @app.post("/api/admin/logout")
    def logout(authorization: str | None = Header(default=None)):
        admin.logout(authorization)
        return {"ok": True}

    @app.get("/api/admin/state")
    def admin_state(authorization: str | None = Header(default=None)):
        admin.require(authorization)
        with controller.condition:
            state = controller.store.state
            event = controller.store.current()
            settings = controller.settings()
            return {
                "wifi_available": wifi is not None,
                "status": controller.status(),
                "settings": settings.model_dump(),
                "events": [{"id": e["id"], "name": e["name"], "created_at": e["created_at"]}
                           for e in state["events"].values()],
                "kiosk": public_url + "/kiosk#" + state["terminal_token"],
                "remote": public_url + "/remote#" + event["remote_token"] if settings.remote_enabled else None,
                "remote_qr": share_qr("remote", event) if settings.remote_enabled else None,
                "gallery": public_url + "/gallery#" + event["gallery_token"] if settings.gallery_enabled else None,
                "gallery_qr": share_qr("gallery", event) if settings.gallery_enabled else None,
            }

    @app.get("/api/admin/wifi")
    def admin_wifi(authorization: str | None = Header(default=None)):
        admin.require(authorization)
        if wifi is None:
            raise HTTPException(404, "Fotobox-WLAN ist nicht konfiguriert.")
        ssid, password = wifi
        escaped_ssid, escaped_password = (re.sub(r'([\\;,:"])', r'\\\1', value) for value in wifi)
        code = qr_svg(f"WIFI:T:WPA;S:{escaped_ssid};P:{escaped_password};;")
        encoded = base64.b64encode(code.encode("ascii")).decode("ascii")
        return {"ssid": ssid, "password": password, "qr": "data:image/svg+xml;base64," + encoded}

    @app.post("/api/admin/settings")
    def admin_settings(body: Settings, authorization: str | None = Header(default=None)):
        admin.require(authorization)
        controller.update_settings(body)
        return {"ok": True}

    @app.post("/api/admin/events")
    def new_event(body: EventName, authorization: str | None = Header(default=None)):
        admin.require(authorization)
        if not body.name.strip():
            raise HTTPException(422, "Name darf nicht leer sein.")
        return {"id": controller.create_event(body.name.strip())}

    @app.post("/api/admin/events/{event_id}/select")
    def select_event(event_id: str, authorization: str | None = Header(default=None)):
        admin.require(authorization)
        controller.select_event(event_id)
        return {"ok": True}

    @app.post("/api/admin/rotate/{scope}")
    def rotate(scope: Literal["remote", "gallery", "download", "kiosk"],
               authorization: str | None = Header(default=None)):
        admin.require(authorization)
        controller.rotate(scope)
        return {"ok": True}

    @app.post("/api/admin/auto")
    def auto_mode(body: Auto, authorization: str | None = Header(default=None)):
        admin.require(authorization)
        controller.set_auto(body.enabled)
        return {"ok": True}

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
