"""Camera adapters. Only the controller worker may call them.

The EOS adapter deliberately starts with the CLI operations verified by
poc/camera (explicit RAM target, one selected EOS, capture and download in
one invocation). It does not claim that repeated preview calls meet a
particular frame rate on real hardware.
"""
import io
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path
from PIL import Image, ImageDraw


class CameraError(RuntimeError):
    pass


def eos_port(text: str) -> str:
    ports = []
    for line in text.splitlines():
        match = re.fullmatch(r"(.+?)\s+(usb:\d+,\d+)\s*", line)
        if match and re.search(r"EOS\s+(600D|Rebel\s+T3i|Kiss\s+X5)\b", match[1], re.I):
            ports.append(match[2])
    if len(ports) != 1:
        raise CameraError(f"Genau eine EOS 600D per USB erforderlich (erkannt: {len(ports)}).")
    return ports[0]


def verify_ram_target(text: str) -> None:
    if "Internal RAM" not in re.findall(r"^Choice:\s+\d+\s+(.+?)\s*$", text, re.M):
        raise CameraError("Internal RAM fehlt. Aufnahmeziel/Kamerakonfiguration prüfen.")


class EosCamera:
    simulated = False

    def __init__(self):
        self.port = None

    def _run(self, args, *, cwd=None, timeout=15):
        try:
            result = subprocess.run(
                ["gphoto2", *args], cwd=cwd, timeout=timeout, capture_output=True,
                text=True, errors="replace", env={**os.environ, "LC_ALL": "C"},
            )
        except FileNotFoundError as exc:
            raise CameraError("gPhoto2 fehlt (sudo apt install gphoto2).") from exc
        except subprocess.TimeoutExpired as exc:
            raise CameraError("Kamera-Timeout. USB und Kamera prüfen.") from exc
        if result.returncode:
            # Raw command output may contain device identifying information.
            raise CameraError(f"gPhoto2 meldet einen Fehler (Code {result.returncode}).")
        return result.stdout

    def connect(self):
        self.port = eos_port(self._run(["--auto-detect"]))
        verify_ram_target(self._run(["--port", self.port, "--get-config", "capturetarget"]))

    def _camera(self):
        if not self.port:
            raise CameraError("Kamera noch nicht erkannt.")
        return ["--port", self.port]

    def preview(self):
        with tempfile.TemporaryDirectory(prefix="fotobox-preview-") as directory:
            self._run(self._camera() + ["--filename", "preview.jpg", "--capture-preview"],
                      cwd=directory)
            path = Path(directory) / "preview.jpg"
            if not path.is_file() or not path.stat().st_size:
                raise CameraError("Kein Vorschaubild übertragen.")
            return path.read_bytes()

    def capture(self, directory: Path) -> Path:
        # Keep setting, shutter and transfer in one PTP session. No retry.
        self._run(self._camera() + [
            "--set-config-value", "capturetarget=Internal RAM",
            "--filename", "capture-%n.%C", "--capture-image-and-download",
        ], cwd=directory, timeout=90)
        files = list(directory.glob("capture-*"))
        if (len(files) != 1 or files[0].suffix.lower() not in (".jpg", ".jpeg")
                or not files[0].is_file() or not files[0].stat().st_size):
            raise CameraError("Genau ein vollständiges JPEG erwartet. Kamera auf Einzelbild/JPEG stellen.")
        return files[0]


class SimCamera:
    """Synthetic camera: no hardware, no private images; for demo and tests."""
    simulated = True

    def __init__(self):
        self.frame = 0

    def connect(self):
        pass

    def _image(self, width, height):
        self.frame += 1
        image = Image.new("RGB", (width, height), "#223647")
        draw = ImageDraw.Draw(image)
        # Large moving target to exercise the motion detector, not a real photo.
        cycle = self.frame % 20
        # A quiet phase followed by movement and then stillness.
        offset = 0 if cycle < 7 or cycle >= 15 else (width // 2 if cycle % 2 else 0)
        draw.rectangle((offset, height // 5, offset + width // 3, 4 * height // 5),
                       fill="#edb86a")
        draw.rectangle((0, height - 45, width, height), fill="#10212a")
        draw.text((12, height - 32), f"SIMULATION  |  {self.frame:05d}  |  {time.strftime('%H:%M:%S')}",
                  fill="white")
        return image

    def preview(self):
        out = io.BytesIO()
        self._image(640, 480).save(out, "JPEG", quality=80)
        return out.getvalue()

    def capture(self, directory):
        path = directory / "capture-1.jpg"
        self._image(1600, 1200).save(path, "JPEG", quality=93)
        return path
