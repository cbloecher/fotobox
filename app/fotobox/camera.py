"""Camera adapters. Only the controller worker may call them."""
import io
import re
import time
from pathlib import Path

from PIL import Image, ImageDraw


EOS_MODEL = re.compile(r"EOS\s+(600D|Rebel\s+T3i|Kiss\s+X5)\b", re.I)


class CameraError(RuntimeError):
    pass


class EosCamera:
    simulated = False

    def __init__(self):
        self.camera = None
        self.gphoto = None
        self.viewfinder_on = False

    def connect(self):
        try:
            import gphoto2 as gp
        except ImportError as exc:
            raise CameraError("Python-Bindings für gPhoto2 fehlen (pip install gphoto2).") from exc

        cameras = [(model, port) for model, port in gp.Camera.autodetect()
                   if port.startswith("usb:") and EOS_MODEL.search(model)]
        if len(cameras) != 1:
            raise CameraError(f"Genau eine EOS 600D per USB erforderlich (erkannt: {len(cameras)}).")
        model, port = cameras[0]
        ports = gp.PortInfoList()
        ports.load()
        abilities = gp.CameraAbilitiesList()
        abilities.load()
        camera = gp.Camera()
        camera.set_port_info(ports[ports.lookup_path(port)])
        camera.set_abilities(abilities[abilities.lookup_model(model)])
        camera.init()
        self.camera = camera
        self.gphoto = gp
        target = camera.get_single_config("capturetarget")
        if "Internal RAM" not in list(target.get_choices()):
            raise CameraError("Internal RAM fehlt. Aufnahmeziel/Kamerakonfiguration prüfen.")
        self.viewfinder_on = bool(camera.get_single_config("viewfinder").get_value())

    def _set_config(self, name, value):
        widget = self.camera.get_single_config(name)
        widget.set_value(value)
        self.camera.set_single_config(name, widget)

    def _set_viewfinder(self, enabled):
        if self.viewfinder_on != enabled:
            self._set_config("viewfinder", int(enabled))
            self.viewfinder_on = enabled

    def close(self):
        if self.camera is None:
            return
        try:
            self._set_viewfinder(False)
        finally:
            camera, self.camera = self.camera, None
            self.viewfinder_on = False
            camera.exit()

    def preview(self):
        self._set_viewfinder(True)
        preview_file = self.camera.capture_preview()
        frame = bytes(preview_file.get_data_and_size())
        if not frame:
            raise CameraError("Kein Vorschaubild übertragen.")
        return frame

    def capture(self, directory: Path) -> Path:
        # Keep capture and download in the same session, with no shutter retry.
        self._set_viewfinder(False)
        if self.camera.get_single_config("drivemode").get_value() != "Single":
            raise CameraError("Kamera für die Aufnahme auf Einzelbild stellen.")
        self._set_config("capturetarget", "Internal RAM")
        photo = self.camera.capture(self.gphoto.GP_CAPTURE_IMAGE)
        suffix = Path(photo.name).suffix.lower()
        if suffix not in (".jpg", ".jpeg"):
            raise CameraError("JPEG erwartet. Kamera auf Einzelbild/JPEG stellen.")
        path = directory / f"capture-1{suffix}"
        self.camera.file_get(photo.folder, photo.name, self.gphoto.GP_FILE_TYPE_NORMAL).save(str(path))
        if not path.is_file() or not path.stat().st_size:
            raise CameraError("Kein vollständiges JPEG übertragen.")
        return path


class SimCamera:
    """Synthetic camera: no hardware, no private images; for demo and tests."""
    simulated = True

    def __init__(self):
        self.frame = 0

    def connect(self):
        pass

    def close(self):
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
