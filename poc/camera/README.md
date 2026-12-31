# PoC 01: Canon EOS 600D via USB/PTP

Stand 2026-12-23: Aufnahme, Vorschau und Live-View auf dem Acer AO722 mit der EOS 600D getestet.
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

Die Kamera klappt für Live-View den Spiegel hoch und liest den Hauptsensor aus. Ein Preview-JPEG ist nicht das vollaufgelöste Foto. gphoto2 kann mit `--capture-movie=5s` einen zeitlich begrenzten MJPEG-Strom als `movie.mjpg` im jeweiligen Laufverzeichnis speichern (kein Echtzeit-Webstream in diesem PoC). Kamera nicht gleichzeitig aus einem zweiten Prozess ansteuern. Bei einem USB-Fehler ggf. Kamera aus-/einschalten. Bilddateien mit einem lokalen Bildbetrachter öffnen; MJPEG-Datei z.B. mit ffplay (optional `sudo apt install ffmpeg`) überprüfen.

## 3. Wiederholbarkeit

```bash
python3 poc/camera/camera_poc.py capture --count 3
python3 poc/camera/camera_poc.py live --seconds 5
python3 poc/camera/camera_poc.py capture
python3 poc/camera/camera_poc.py live --seconds 5
```

Jeder Lauf hat ein eindeutiges Verzeichnis unter `artifacts/camera/`; der PoC zeigt Dateiname, Größe und bei Fotos die Dauer an. Die lokale Ausgabe wird nicht versioniert. Die Kamera kann dabei je Kommando eine neue PTP-Sitzung öffnen. Für die spätere Fotobox prüfen wir eine dauerhaft geöffnete Sitzung (libgphoto2-Bindings), damit Livebild und Fotoaufnahme koordiniert werden können.

## Hardware-Abnahme

Test am 23.12.2026 unter Debian 13 mit gphoto2 2.5.28 und libgphoto2 2.5.31 als normaler Benutzer. Die Kamera meldete keinen Kartenspeicher. Aufnahmeziel war `Internal RAM`, Bildformat Large Fine JPEG. Ob der Kartenschacht physisch leer war, wurde nicht vor Ort geprüft.

- Einzelaufnahme in 3,04 s, danach drei Aufnahmen in 2,65 / 2,62 / 2,84 s. Die Zeiten umfassen jeweils den gphoto2-Aufruf mit Auslösung und Download.
- ffprobe dekodierte vier JPEGs mit 5184 × 3456 Pixeln und zwei Vorschauen (`thumb_preview.jpg`) mit 1056 × 704 Pixeln.
- Vor und nach der Dreierserie dekodierte ffprobe 48 bzw. 46 MJPEG-Bilder mit 1056 × 704 Pixeln. Bei jeweils fünf angeforderten Sekunden entspricht das ungefähr 9,6 bzw. 9,2 Bildern/s.
- Eine USB-Trennung während des Betriebs wurde nicht getestet.


- [x] USB-Gerät und EOS 600D als normaler Benutzer erkannt.
- [x] Kamera-Konfiguration abrufbar, Aufnahmeziel Internal RAM vorhanden.
- [ ] Ein vollständiges, lesbares Foto ohne SD-Karte gespeichert.
- [x] Drei aufeinanderfolgende Aufnahmen ohne Dateiverlust.
- [x] Vorschaubild lesbar; kurzer MJPEG-Stream abspielbar.
- [x] Wechsel Livebild → Foto → Livebild erfolgreich.
- [ ] Verhalten bei USB-Trennung/Kamera aus: deutliche Fehlermeldung, kein unkontrolliertes erneutes Auslösen.
- [x] Transferdauer, Stream-Auflösung und gefühlte/r gemessene Bildrate dokumentiert.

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

## USB-Steuerung im Modus M

Am 23.12.2026 auf dem Acer AO722 mit der EOS 600D getestet. Photobooth-App war beendet. Die Kamera meldete `Manual`, das Objektiv stand bei der Aufnahme auf 36 mm. Die Werte hängen von Modus, Objektiv und Blitz ab.

| Parameter | Ausgangswert | Testwert |
|---|---|---|
| `iso` | Auto | 400 |
| `aperture` | 5.6 | 8 |
| `shutterspeed` | 1/125 | 1/100 |
| `whitebalance` | Auto | Daylight |
| `meteringmode` | Evaluative | Spot |
| `picturestyle` | Auto | Neutral |
| `focusmode` | One Shot | AI Servo |
| `drivemode` | Single | Continuous |
| `imageformat` | Large Fine JPEG | Medium Fine JPEG |

Die ersten vier Testwerte waren gemeinsam bei einer Aufnahme über Internal RAM aktiv. Das dekodierte JPEG hatte 5184 × 3456 Pixel. EXIF bestätigte ISO 400, f/8, 1/100 s und nichtautomatischen Weißabgleich. Die übrigen fünf Einstellungen wurden einzeln geändert und zurückgelesen. Nach dem Wiederherstellen unterschied sich die vollständige Ausgabe von `gphoto2 --list-all-config` nur bei der Uhrzeit.

Für die JPEG-Größe wurde das Systemprogramm gphoto2 verwendet. Die Python-Bindings der App meldeten für das ursprüngliche Format `L`. Vor dem Setzen die Auswahlwerte mit derselben Bibliothek abfragen, die sie später schreibt.

In dieser Konfiguration bot gphoto2 ISO Auto und 100–6400, f/4,5–29 sowie 30 s bis 1/200 s und Bulb an. Die Obergrenze von 1/200 s ist der Wert dieser Sitzung. Fokusmotor, Autofokus und Blitz wurden danach separat geprüft. Das [Testprotokoll zu Fokus und Blitz](../../docs/tests/2026-12-23-eos-600d-fokus-blitz.md) enthält Messwerte, Testablauf und offene Punkte.
