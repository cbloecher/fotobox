# PoC 01: Canon EOS 600D via USB/PTP

Stand 2026-12-23: implementiert und offline getestet; Hardwaretest auf o722 ausstehend.
Ziel: Auslösen, direkte USB-Übertragung ohne SD-Karte, Vorschaubild und kurzer Live-View-Stream.
Zielplattform später Raspberry Pi 4; der PoC nutzt Linux-Standardwerkzeuge.

## Vorbereitung auf o722 (Debian/Ubuntu)

Kamera mit geladenem Akku und Objektiv, USB-Mini-B-Datenkabel (nicht HDMI).
Kamera ausgeschaltet anschließen, ohne SD-Karte einschalten, Modus M (oder P für einfachen ersten Test), Einzelbild/JPEG wählen. Für den ersten Versuch Objektiv auf MF stellen und fokussieren; in M passende Belichtung einstellen. Wenn nötig im Kameramenü „Auslösen ohne Karte“ aktivieren. Automatisches Abschalten während der Versuche deaktivieren. Gehäuse nicht öffnen.

Im Terminal:

```bash
sudo apt update
sudo apt install -y git python3 gphoto2 usbutils
git clone https://github.com/cbloecher/fotobox.git
cd fotobox
lsusb
python3 poc/camera/camera_poc.py probe
python3 poc/camera/camera_poc.py config
```

Der PoC muss als normaler Benutzer laufen. Bei „Could not claim the USB device“ zuerst andere Kamera-Programme und Dateimanager schließen bzw. eine automatisch eingebundene Kamera aushängen (z.B. GVFS). Bei Zugriffsfehlern udev-/USB-Berechtigungen prüfen; nicht dauerhaft root oder pauschale chmod-Regeln einsetzen.

## 1. Einzelaufnahme ohne Karte (Priorität)

```bash
gphoto2 --get-config capturetarget
python3 poc/camera/camera_poc.py capture
```

Der Konfigurationswert `Internal RAM` muss verfügbar sein. Aufnahmeziel setzen, auslösen und Bild herunterladen geschieht je Aufnahme im selben gphoto2-Aufruf:

```bash
mkdir -p artifacts/manual
cd artifacts/manual
gphoto2 --set-config-value 'capturetarget=Internal RAM' \
  --filename 'photo-%n.%C' --capture-image-and-download
cd ../..
```

Manuellen Befehl nur in einem neuen/leeren Verzeichnis ausführen. JPEG/RAW-Erweiterungen kommen automatisch von der Kamera. Der interne Speicher ist flüchtig: bei abgebrochener USB-Übertragung kann das Bild verloren gehen. Keine automatische Wiederholung einer fehlgeschlagenen Auslösung. Der PoC ändert das Aufnahmeziel explizit, andere Kameraeinstellungen nicht; eine automatische Wiederherstellung des Aufnahmeziels erfolgt nicht. Kameraeinstellungen bei späterer normaler Nutzung prüfen.

## 2. Live-View

```bash
python3 poc/camera/camera_poc.py preview
python3 poc/camera/camera_poc.py live --seconds 5
```

Die Kamera klappt für Live-View den Spiegel hoch und liest den Hauptsensor aus. Ein Preview-JPEG ist nicht das vollaufgelöste Foto. gphoto2 kann mit `--capture-movie=5s` einen zeitlich begrenzten MJPEG-Strom speichern (kein Echtzeit-Webstream in diesem PoC). Kamera nicht gleichzeitig aus einem zweiten Prozess ansteuern. Bei einem USB-Fehler ggf. Kamera aus-/einschalten. Bilddateien mit einem lokalen Bildbetrachter öffnen; MJPEG-Datei z.B. mit ffplay (optional `sudo apt install ffmpeg`) überprüfen.

## 3. Wiederholbarkeit

```bash
python3 poc/camera/camera_poc.py capture --count 3
python3 poc/camera/camera_poc.py live --seconds 5
python3 poc/camera/camera_poc.py capture
python3 poc/camera/camera_poc.py live --seconds 5
```

Jeder Lauf hat ein eindeutiges Verzeichnis unter `artifacts/camera/`; der PoC zeigt Dateiname, Größe und bei Fotos die Dauer an. Die lokale Ausgabe wird nicht versioniert. Die Kamera kann dabei je Kommando eine neue PTP-Sitzung öffnen. Für die spätere Fotobox prüfen wir eine dauerhaft geöffnete Sitzung (libgphoto2-Bindings), damit Livebild und Fotoaufnahme koordiniert werden können.

## Hardware-Abnahme

- [ ] USB-Gerät und EOS 600D als normaler Benutzer erkannt.
- [ ] Kamera-Konfiguration abrufbar, Aufnahmeziel Internal RAM vorhanden.
- [ ] Ein vollständiges, lesbares Foto ohne SD-Karte gespeichert.
- [ ] Drei aufeinanderfolgende Aufnahmen ohne Dateiverlust.
- [ ] Vorschaubild lesbar; kurzer MJPEG-Stream abspielbar.
- [ ] Wechsel Livebild → Foto → Livebild erfolgreich.
- [ ] Verhalten bei USB-Trennung/Kamera aus: deutliche Fehlermeldung, kein unkontrolliertes erneutes Auslösen.
- [ ] Transferdauer, Stream-Auflösung und gefühlte/r gemessene Bildrate dokumentiert.

## Offline-Tests

```bash
python3 -m unittest discover -s poc/camera -v
```

Die Tests simulieren gphoto2-Ausgaben und Dateierzeugung bzw. Prozessfehler. Sie bestätigen die Programmlogik, nicht die tatsächliche USB-Kommunikation, Bilddekodierung oder Kameraelektronik.

## Quellen

- [gPhoto: unterstützte Kameras (EOS 600D)](https://gphoto.sourceforge.io/proj/libgphoto2/support.php)
- [gPhoto: Remote control / Capture Target und Liveview](https://gphoto.github.io/doc/remote/)
- [Debian: gphoto2-Kommandozeilenreferenz](https://manpages.debian.org/trixie/gphoto2/gphoto2.1.en.html)
- [Canon EOS 600D Handbuch, S. 124 und 166: Live View, Auslösen ohne Karte](https://gdlp01.c-wss.com/gds/7/0300008087/01/EOS_600D_Instruction_Manual_EN.pdf)
- [Waveshare Display 16645](https://www.waveshare.com/15.6inch-hdmi-lcd-h-with-case.htm)
