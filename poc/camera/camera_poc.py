#!/usr/bin/env python3
"""EOS 600D USB-PoC (o722 / Raspberry Pi): requires gphoto2, not Python bindings."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime


class CameraError(RuntimeError):
    pass


def run_gphoto(args, *, cwd=None, timeout=60):
    command = ["gphoto2", *args]
    try:
        result = subprocess.run(
            command, cwd=cwd, timeout=timeout, capture_output=True,
            text=True, errors="replace", env={**os.environ, "LC_ALL": "C"},
            check=False,
        )
    except FileNotFoundError as exc:
        raise CameraError("gphoto2 fehlt: sudo apt install gphoto2") from exc
    except subprocess.TimeoutExpired as exc:
        raise CameraError(f"Timeout ({timeout}s): {' '.join(command)}; "
                          "Kamera/USB prüfen, nicht blind erneut auslösen.") from exc
    if result.returncode:
        raise CameraError(f"gphoto2 exit={result.returncode}: {' '.join(command)}\n"
                          f"{result.stdout}\n{result.stderr}".strip())
    if result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr)
    return result.stdout


def eos_port(text):
    """Select exactly one EOS 600D (including regional aliases)."""
    matches = []
    for line in text.splitlines():
        match = re.fullmatch(r"(.+?)\s+(usb:\d+,\d+)\s*", line)
        if match and re.search(r"EOS\s+(600D|Rebel\s+T3i|Kiss\s+X5)\b",
                               match[1], re.I):
            matches.append(match[2])
    if len(matches) != 1:
        raise CameraError(f"Erwartet genau eine EOS 600D per USB, erkannt: {len(matches)}.\n{text}")
    return matches[0]


def verify_ram_target(text):
    """Check that the driver exposes the expected English menu value."""
    choices = re.findall(r"^Choice:\s+\d+\s+(.+?)\s*$", text, re.MULTILINE)
    if "Internal RAM" not in choices:
        raise CameraError("Kein eindeutig auswählbares Internal RAM; "
                          "capturetarget prüfen. Es wird nicht ausgelöst.\n" + text)


def output_dir(root, prefix):
    root.mkdir(parents=True, exist_ok=True)
    label = datetime.now().strftime("%Y%m%d-%H%M%S")
    return Path(tempfile.mkdtemp(prefix=f"{prefix}-{label}-", dir=root))


def saved_files(directory, pattern):
    paths = sorted(p for p in directory.glob(pattern) if p.is_file())
    if not paths or any(p.stat().st_size == 0 for p in paths):
        raise CameraError(f"Keine vollständige nichtleere Ausgabe in {directory}.")
    for p in paths:
        print(f"Datei: {p} ({p.stat().st_size:,} Bytes)")
    return paths


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Muss mindestens 1 sein.")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("artifacts/camera"),
                        help="Ausgabeverzeichnis (Standard: artifacts/camera)")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("probe", help="Version, Erkennung und Kamerainformation")
    sub.add_parser("config", help="Verfügbare Kameraeinstellungen lesen")
    sub.add_parser("preview", help="Ein Live-View-Vorschaubild speichern")
    live = sub.add_parser("live", help="Begrenzten MJPEG-Vorschaustream speichern")
    live.add_argument("--seconds", type=positive_int, default=5)
    capture = sub.add_parser("capture", help="Foto via Internal RAM + USB speichern")
    capture.add_argument("--count", type=positive_int, default=1)
    args = parser.parse_args(argv)
    try:
        if args.action == "probe":
            print(run_gphoto(["--version"]), end="")
        detected = run_gphoto(["--auto-detect"], timeout=20)
        print(detected, end="")
        port = eos_port(detected)
        camera = ["--port", port]
        if args.action == "probe":
            print(run_gphoto(camera + ["--summary"]), end="")
            print(run_gphoto(camera + ["--abilities"]), end="")
        elif args.action == "config":
            print(run_gphoto(camera + ["--list-all-config"]), end="")
        elif args.action == "preview":
            directory = output_dir(args.out, "preview")
            print(run_gphoto(camera + ["--filename", "preview.jpg", "--capture-preview"],
                             cwd=directory), end="")
            # gphoto2 2.5.28 prepends thumb_ to the requested filename.
            thumb = directory / "thumb_preview.jpg"
            saved_files(directory, thumb.name if thumb.exists() else "preview.jpg")
        elif args.action == "live":
            directory = output_dir(args.out, "live")
            # gphoto2 writes movie.mjpg in its working directory.
            print(run_gphoto(camera + [f"--capture-movie={args.seconds}s"],
                             cwd=directory, timeout=args.seconds + 60), end="")
            saved_files(directory, "movie.mjpg")
        elif args.action == "capture":
            # Never silently fall back to a card or split setting/capture/download.
            verify_ram_target(run_gphoto(camera + ["--get-config", "capturetarget"]))
            directory = output_dir(args.out, "capture")
            for number in range(1, args.count + 1):
                prefix = f"photo-{number:03d}-"
                start = time.monotonic()
                print(run_gphoto(camera + [
                    "--set-config-value", "capturetarget=Internal RAM",
                    "--filename", prefix + "%n.%C",
                    "--capture-image-and-download",
                ], cwd=directory, timeout=90), end="")
                saved_files(directory, prefix + "*")
                print(f"Aufnahme {number}: {time.monotonic() - start:.2f} s")
        return 0
    except (CameraError, OSError) as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Abgebrochen. Kamera und lokale Dateien prüfen.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
