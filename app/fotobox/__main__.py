"""Run one local HTTP server; never use multiple workers for one camera."""
import argparse
import fcntl
import logging
import os
from pathlib import Path

import uvicorn

from .camera import EosCamera, SimCamera
from .controller import Controller
from .store import Store
from .web import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", choices=["eos", "sim"], default="eos")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--data", default=os.environ.get("PHOTOBOX_DATA", "data"))
    parser.add_argument("--public-url", default=os.environ.get("PHOTOBOX_PUBLIC_URL"))
    parser.add_argument("--allow-short-admin-password", action="store_true",
                        help="Kurzes Admin-Passwort für die lokale Entwicklung zulassen.")
    args = parser.parse_args()
    password = os.environ.get("PHOTOBOX_ADMIN_PASSWORD", "")
    wifi_ssid = os.environ.get("PHOTOBOX_WIFI_SSID")
    wifi_password = os.environ.get("PHOTOBOX_WIFI_PASSWORD")
    public_url = args.public_url or f"http://127.0.0.1:{args.port}"
    if args.host not in ("127.0.0.1", "localhost", "::1") and not args.public_url:
        parser.error("Für LAN-Betrieb --public-url mit erreichbarer LAN-Adresse setzen (QR-Codes).")
    min_password_length = 1 if args.allow_short_admin_password else 12
    if len(password) < min_password_length:
        parser.error(f"PHOTOBOX_ADMIN_PASSWORD setzen (mindestens {min_password_length} Zeichen).")
    if bool(wifi_ssid) != bool(wifi_password):
        parser.error("PHOTOBOX_WIFI_SSID und PHOTOBOX_WIFI_PASSWORD gemeinsam setzen.")
    logging.basicConfig(level=logging.INFO)
    camera = SimCamera() if args.camera == "sim" else EosCamera()
    root = Path(args.data).resolve()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Prevent accidentally running two independent controllers against one data
    # directory. Also run only one server per physical EOS, even with other roots.
    with (root / ".server.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Dieses Datenverzeichnis wird bereits von einer Fotobox verwendet.")
        app = create_app(Controller(Store(root), camera), password, public_url,
                         min_password_length=min_password_length,
                         wifi=(wifi_ssid, wifi_password) if wifi_ssid and wifi_password else None)
        uvicorn.run(app, host=args.host, port=args.port, access_log=False, workers=1,
                    proxy_headers=False)


if __name__ == "__main__":
    main()
