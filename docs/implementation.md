# Eigene Fotobox – Anwendung und Betrieb

## Stand

Erste vollständige softwareseitige Umsetzung für private Feiern. Die ursprüngliche [Roadmap](design-roadmap.md) bleibt die Entscheidungsgrundlage. Stufen 1–5 sind auf Softwareebene umgesetzt; die praktische Hardware-Abnahme aus Stufe 0 wird auf Wunsch vorerst übersprungen und bei Bedarf mit den früheren Codex-Testergebnissen ergänzt.

| Funktion | Stand |
|---|---|
| Einzel-/Serienaufnahme mit Countdown, Vorschau, Veranstaltungsablage | implementiert |
| Livebild, Status, Wiederverbindung nach Fehler | implementiert; echter USB-Betrieb noch ungetestet |
| Galerie, getrennte Administration, optionaler Original-Download per Foto-QR | implementiert |
| Optionaler Smartphone-Auslöser mit eigener QR-Freigabe | implementiert |
| Serverseitige Bewegungserkennung, Einzel-/Serienautomatik, Sperrzeit, Admin-Stopp | implementiert; reale Erkennung und Leistungsgrenzen noch zu testen |
| Audio beim Countdown | optional; Browser-Audio kann eine vorherige Touch-Geste erfordern |
| Vollbild | falls Browser Fullscreen-API unterstützt; alternativ vorhandener Browser/Kiosk |
| Rahmen, Collage, Drucker, KI | bewusst nicht Bestandteil der ersten Version |

## Installation

Linux mit Python >= 3.10 (z. B. Debian/Ubuntu bzw. Raspberry Pi OS), ein Serverprozess pro Kamera. Kein Node-Build, keine Datenbank, kein Docker nötig. Abhängigkeiten ausschließlich auf dem Linux-Rechner: FastAPI/Uvicorn für HTTP, Pillow für JPEG/Bewegungsanalyse, ReportLab für QR-SVG. Der PoC bleibt davon unabhängig.

```bash
sudo apt install python3 python3-venv gphoto2
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
read -rsp 'Admin-Passwort (mind. 12 Zeichen): ' PHOTOBOX_ADMIN_PASSWORD; echo
export PHOTOBOX_ADMIN_PASSWORD
python -m app --camera sim
```

Die Simulation erzeugt deutlich gekennzeichnete Testbilder, abwechselnd mit ruhigen Phasen und einem bewegten Muster. Sie kann ohne EOS gestartet werden. Browser lokal: http://127.0.0.1:8000/admin. Nach der Anmeldung den Terminal-Link öffnen.

Für echten Betrieb Kamera auf JPEG/Einzelbild, USB-Verbindung und Auslösen ohne Karte gemäß [Kamera-PoC](../poc/camera/README.md) vorbereiten. Keine weiteren Kameraprogramme parallel öffnen. Tablet und Linux-Rechner müssen im selben dafür vorgesehenen WLAN bzw. miteinander erreichbaren lokalen Netz sein. Beispiel:

```bash
python -m app --camera eos --host 0.0.0.0 \
  --public-url http://192.168.4.1:8000 --data data
```

`192.168.4.1` ist **nur ein Beispiel**, durch die tatsächliche, vom Tablet/Handy erreichbare IP ersetzen. Ohne explizite Public URL ist nur lokaler Betrieb vorgesehen. Die Public URL wird zur Erzeugung der QR-Codes benutzt. Eine feste IP/DHCP-Reservierung erleichtert den Dauerbetrieb. Standardport 8000, mit `--port` anpassbar. Passwort nicht als Kommandozeilenargument oder im Git speichern; für dauerhafte Installation aus einer geschützten Umgebungsdatei/einem Dienst laden.

## Bedienung

1. Admin-Seite öffnen und anmelden. Event anlegen oder auswählen.
2. Countdown, Anzahl und Abstand der Serienbilder sowie Vorschauzeit konfigurieren.
3. Terminal-Link auf dem SM-T530 öffnen. Einmalig per Link/Schlüssel verbinden; Vollbild optional über die Schaltfläche oder Browser-Kioskmodus.
4. Gäste wählen ein Foto oder eine Serie. Das Terminal zeigt Rückmeldung, Countdown, Aufnahmezustand und Vorschau; danach kehrt es zur Aufnahmebereitschaft zurück.
5. Bei Bedarf Galerie und/oder Foto-Download in den Einstellungen freigeben. Im Vorschaubild führt der Foto-QR zum exakten Original; bei Serien kann jedes Einzelbild ausgewählt werden. Die Galerie zeigt kleine Vorschaubilder, paginiert und ohne automatisches Laden von Originalen.
6. Handy-Fernauslösung freigeben. Über den separaten QR-Code öffnet sich die Gast-Fernbedienung. Keine native App. Beide Geräte zeigen denselben Zustand. Bei laufender Aufnahme werden weitere Auslöser abgewiesen, nie in eine Warteschlange aufgenommen.
7. Automatik in der Administration nur bei bereiter Kamera aktivieren. Vorher Gäste informieren. Während Automatik aktiv ist, sind manuelle Auslöser deaktiviert. Nach einer ruhigen Phase muss die Bewegungsänderung über die konfigurierten Schwellenwerte/Mindestdauer liegen. Nach der Aufnahme gelten Sperrzeit und erneute Ruhephase. Die Automatik stoppt bei Kamera-/Transferfehlern, nach einem Serverneustart ist sie immer aus. Admin-Stopp bricht eine laufende Warte-/Serienphase ab; eine bereits ausgelöste Aufnahme wird noch sicher zu Ende übertragen.

## Daten und Zugriff

```text
data/                      außerhalb Git (Standard)
  settings.json            aktive Veranstaltung, Einstellungen, Freigabeschlüssel
  .server.lock             verhindert zweite Instanz mit demselben Datenverzeichnis
  events/<event-id>/
    <photo-id>/
      original.jpg         unverändertes vollständig geprüftes JPEG
      thumb.jpg             maximal 640 x 480
      photo.json            Zeit, Event, Sequenz-ID und Bildnummer
    .failed-<photo-id>/     ggf. empfangene, aber nicht veröffentlichte/defekte Dateien
    .pending-*/             ggf. Reste nach harter Prozessunterbrechung
```

Originale werden nicht überschrieben; veröffentlichte Ordner entstehen per atomarem Umbenennen nach vollständiger JPEG-Dekodierung und Thumbnail-Erstellung. Ausfälle während Serien lassen vorherige veröffentlichte Bilder bestehen. In internen RAM aufgenommene Bilder können bei USB-Abbruch trotzdem verloren gehen. Keine vollständige Datensicherung oder Stromausfallsicherheit zugesagt. Datenverzeichnis privat halten und bei Bedarf sichern; niemals in das öffentliche Repo übernehmen. Fehler-/Pending-Verzeichnisse können lokal auf wiederherstellbare Bilder geprüft werden, erscheinen aber nie in der Galerie.

Admin-Sitzung, Terminal, Fernbedienung, Galerie und Foto-Download besitzen getrennte Zugänge. Gastfreigaben sind standardmäßig deaktiviert und gelten nur für das aktuelle Event. Die erneute Auswahl eines alten Events reaktiviert dessen gespeicherte Freigaben; bei Bedarf Schlüssel widerrufen/erneuern. Fernbedienung erhält keine Fotos oder Livebilder. Ein Foto-Link enthält die eindeutige Foto-ID und den veranstaltungsbezogenen Download-Schlüssel. Der QR-Code muss wie der zugehörige Link behandelt werden. Admin kann getrennte Schlüssel erneuern; bereits heruntergeladene Fotos lassen sich nicht zurückrufen. Admin-Sitzungen laufen nach zwölf Stunden oder Neustart ab. Die HTTP-Zugriffsprotokollierung ist im vorgesehenen Startbefehl deaktiviert, damit Gastlinks nicht unnötig ins Log gelangen.

**Netzgrenze:** Standardmäßig bindet die App nur lokal; im WLAN ist HTTP ohne Transportverschlüsselung vorgesehen. Nur in einem vertrauenswürdigen, begrenzten Veranstaltungsnetz betreiben, keine öffentliche Portweiterleitung. Bei Bedarf HTTPS über einen Reverse Proxy mit passender Public URL und vertrauenswürdigem Zertifikat (alte Tablet-Browser vorher prüfen). Fotoaufnahmen können andere Gäste enthalten: Galerie/Download nur bewusst freigeben; die Automatik ist als aktiv sichtbar.

## Architektur und bewusste Entscheidungen

- `app/camera.py`: EOS-CLI und austauschbare Simulation. Explizites USB-Modell und RAM-Ziel aus dem bestehenden PoC übernommen. Aufnahme und Download in einem Aufruf, keine automatische Wiederholung. Eine JPEG-Aufnahme pro Auslösung; RAW/RAW+JPEG für diese Version nicht unterstützt. Der eigentliche PoC ist unverändert.
- `app/controller.py`: exklusiver Kamera-Worker, Zustände Verbindung → bereit → Countdown → Aufnahme/Transfer → Vorschau → bereit (bzw. Fehler/Wiederverbindung). Serienabstände liegen **nach** dem Transfer des vorherigen Fotos; keine parallele USB-Steuerung. Motion-Detection auf kleinem Graustufenbild 80 × 60, kein OpenCV oder KI. Kamera-/Datei-I/O außerhalb der Zustands-Sperre.
- `app/store.py`: Dateisystem und atomare JSON-Metadaten. SQLite erst bei tatsächlichem Zusatzbedarf. Keine kontinuierliche Livebild-Speicherung, kein Cloud-Upload.
- `app/web.py`: FastAPI-Schnittstellen, rollenbezogene Zugriffsschlüssel, QR-Erzeugung, HTML/Dateiauslieferung. Admin muss explizit Gastzugänge freigeben.
- `app/static/`: vier schlanke Browseransichten (Terminal, Fernbedienung, Galerie, Admin), ES5/HTML/CSS und XMLHttpRequest. Kein WebSocket, kein JS-Framework, keine externen Schriftarten oder Bibliotheken. Status per Polling, kleines JPEG bei neuem Frame. Zielrate konfigurierbar 1–10 FPS (Standard 3); tatsächliche Vorschaugeschwindigkeit hängt von CLI/USB und Tablet ab. Keine Echtzeit-Garantie für Countdown bei langsamem Kamerazugriff.
- `app/__main__.py`: Start einer Instanz, Sim/EOS-Auswahl, lokale/LAN-Basisadresse und Passwort über Umgebung. Kein zweiter Worker/Server pro EOS, auch nicht mit anderem Datenpfad.
- Kamera- und UI-Adapter bewusst einfach gewählt. Bei realen Messungen ggf. dauerhaft geöffnete libgphoto2-Sitzung statt wiederholter CLI-Preview-Aufrufe oder niedrigeres Preview-Tempo. Keine unnötige Kompatibilitätsschicht für andere Kameramodelle.

## Tests und noch offene Verifikation

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s poc/camera -v
python -m unittest discover -s tests -v
```

Am 30.12.2026 lokal bestanden: unveränderte zehn PoC-Offline-Tests und 13 neue Komponenten-/HTTP-/Zustandsmaschinen-Tests (einschließlich paralleler Auslösung, Teilfehler, Rollenfreigaben, Events, QR-SVG, Foto-Download, Automatik-Stopp). JavaScript-Syntax aller fünf Skripte mit Node geprüft. Der Uvicorn-Server wurde im lokalen Simulationsmodus erfolgreich per echtem HTTP geprüft: Admin-Anmeldung, Konfiguration, Livebild, Handy-Auslösung, Original-Download, QR-SVG und Galerie. Das sind keine Tests an der EOS 600D oder am SM-T530.

Optionaler reproduzierbarer Browser-E2E-Test:
```bash
pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```
Der lokale Browserlauf war blockiert, da die Chromium-Binärdatei in der Entwicklungsumgebung fehlte. Ein CI-Workflow ist für Backend, ursprünglichen PoC und den modernen Chromium-Browsertest vorbereitet. Der Browser-Test prüft Admin-Anmeldung, Freigaben, Livebild, Handy-Serie, Foto-QR, Galerie und Original-Download in getrennten Browserkontexten. Auch ein erfolgreicher moderner Browserlauf ersetzt nicht die praktische Android-5-Abnahme.

**Bei Bedarf später:** Codex-Hardwareprotokolle des Kamera-PoC befragen; Livebild/USB-Aufnahme/Wechsel zurück zum Livebild, Serien, Aufnahme-/Transferzeiten, Wiederverbindung und Bildrate am o722/Pi messen. QR-Codes tatsächlich mit einem Smartphone scannen; Tablet-Browser, Vollbild, Bildladezeit und Audio praktisch testen. Empfindlichkeit, Mindestdauer, Sperrzeit und Lichtwechsel bei der Automatik einstellen. Vor einer Feier einen kompletten Testlauf inklusive Datensicherung durchführen.
