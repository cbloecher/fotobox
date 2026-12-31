"""Optional Chromium end-to-end smoke: python tests/browser_smoke.py.

Requires Playwright and installed Chromium (or set PLAYWRIGHT_CHROMIUM_EXECUTABLE).
No camera, external site or pre-existing server needed.
"""
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    password = "browser-only-test-1234"
    url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as root:
        env = {**os.environ, "PHOTOBOX_ADMIN_PASSWORD": password}
        server = subprocess.Popen([sys.executable, "-m", "app.fotobox", "--camera", "sim", "--port", str(port),
                                   "--data", root], env=env)
        errors = []
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(url + "/admin", timeout=0.3):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Demo server unavailable")
            with sync_playwright() as pw:
                args = {"headless": True}
                executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
                if executable:
                    args["executable_path"] = executable
                browser = pw.chromium.launch(**args)
                def page(width, height):
                    context = browser.new_context(viewport={"width": width, "height": height})
                    p = context.new_page()
                    p.on("pageerror", lambda error: errors.append(str(error)))
                    return p
                admin = page(1280, 900)
                kiosk = page(1024, 768)
                remote = page(390, 844)
                gallery = page(390, 844)

                admin.goto(url + "/admin")
                admin.locator("#password").fill(password)
                admin.locator("#login-form button").click()
                expect(admin.locator("#settings")).to_be_visible()
                expect(admin.locator("#status")).to_contain_text("Bereit")
                admin.locator('[name="countdown"]').fill("1")
                admin.locator('[name="review_seconds"]').fill("10")
                admin.locator('[name="series_interval"]').fill("1")
                for name in ("gallery_enabled", "remote_enabled", "download_enabled"):
                    admin.locator('[name="' + name + '"]').check()
                admin.locator("#save-settings").click()
                expect(admin.locator("#gallery-link")).to_be_visible()
                expect(admin.locator("#remote-link")).to_be_visible()

                kiosk.goto(admin.locator("#kiosk-link").input_value())
                expect(kiosk.locator("#single")).to_be_enabled()
                expect(kiosk.locator("#live")).to_be_visible()
                kiosk.wait_for_function("document.getElementById('live').naturalWidth > 0")
                remote.goto(admin.locator("#remote-link").get_attribute("href"))
                expect(remote.locator("#series")).to_be_enabled()
                remote.locator("#series").click()
                expect(kiosk.locator("#review-image")).to_be_visible(timeout=12000)
                expect(kiosk.locator("#strip button")).to_have_count(3)
                expect(kiosk.locator("#photo-qr")).to_be_visible()
                kiosk.wait_for_function("document.getElementById('photo-qr').naturalWidth > 0")
                gallery.goto(admin.locator("#gallery-link").get_attribute("href"))
                expect(gallery.locator(".photo-card")).to_have_count(3)
                with gallery.expect_download() as downloaded:
                    gallery.get_by_text("Original speichern").first.click()
                assert downloaded.value.suggested_filename.endswith(".jpg")
                assert downloaded.value.failure() is None
                if os.environ.get("PHOTOBOX_SMOKE_SCREENSHOTS"):
                    folder = Path(os.environ["PHOTOBOX_SMOKE_SCREENSHOTS"])
                    folder.mkdir(parents=True, exist_ok=True)
                    for name, p in (("admin", admin), ("kiosk", kiosk), ("remote", remote), ("gallery", gallery)):
                        p.screenshot(path=str(folder / (name + ".png")), full_page=True)
                browser.close()
            assert not errors, errors
            print("Browser smoke passed: admin, tablet, smartphone series, gallery and original download")
        finally:
            server.terminate()
            server.wait(timeout=15)


if __name__ == "__main__":
    main()
