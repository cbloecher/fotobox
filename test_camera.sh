#!/usr/bin/env bash
# Canon EOS 600D am LXQt-Desktop. F wechselt das Vollbild, Q beendet mpv.
set -euo pipefail

case "${1:-}" in
    --windowed) mode=--no-fullscreen ;;
    ""|--fullscreen) mode=--fullscreen ;;
    *) echo "Aufruf: $0 [--fullscreen|--windowed]" >&2; exit 2 ;;
esac
if [[ -z ${DISPLAY:-} ]]; then
    echo "Bitte im Terminal des grafischen Desktops starten." >&2
    exit 1
fi

# Nur die automatisch eingebundene Canon aus dem Dateimanager lösen.
uri='gphoto2://Canon_Inc._Canon_Digital_Camera/'
if command -v gio >/dev/null && gio mount -l | grep -F "$uri" >/dev/null; then
    gio mount -u "$uri"
fi

gphoto2 --stdout --capture-movie |
    mpv --no-config --vo=x11 --no-audio --profile=low-latency --untimed \
        --demuxer-lavf-format=mjpeg --cache=no --demuxer-thread=no \
        --vd-lavc-o=lowres=1 --sws-scaler=fast-bilinear --title=Fotobox "$mode" -
