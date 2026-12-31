# Eigene Fotobox – Anwendung und Betrieb

## Stand

Die Fotobox wurde lokal mit EOS 600D, Acer AO722 und Galaxy Tab 4 SM-T530 unter Android 5.0.2 erprobt. Die [Roadmap](design-roadmap.md) beschreibt die weiteren Entwicklungsstufen.

| Funktion | Stand |
|---|---|
| Einzel-/Serienaufnahme mit Countdown, Vorschau, Veranstaltungsablage | lokaler Test an der EOS 600D bestätigt |
| Livebild, Status, Wiederverbindung nach Fehler | Vorschau und Rückkehr zum Livebild im lokalen Test bestätigt. USB-Unterbrechungen bleiben separat zu prüfen. |
| Galerie, getrennte Administration, optionaler Original-Download per Foto-QR | implementiert |
| Optionaler Smartphone-Auslöser mit eigener QR-Freigabe | implementiert |
| Serverseitige Bewegungserkennung, Einzel-/Serienautomatik, Sperrzeit, Admin-Stopp | implementiert; reale Erkennung und Leistungsgrenzen noch zu testen |
| Audio beim Countdown | optional; Browser-Audio kann eine vorherige Touch-Geste erfordern |
| Android-Terminal | Vollbild, Livebild, Galerie und PIN-Ausstieg lokal am SM-T530 bestätigt |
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
python -m app.fotobox --camera sim
```

Die Simulation erzeugt deutlich gekennzeichnete Testbilder, abwechselnd mit ruhigen Phasen und einem bewegten Muster. Sie kann ohne EOS gestartet werden. Browser lokal: http://127.0.0.1:8000/admin. Nach der Anmeldung den Terminal-Link öffnen.

Für den WLAN-QR-Code im Adminbereich beim Start `PHOTOBOX_WIFI_SSID` und `PHOTOBOX_WIFI_PASSWORD` mit den Daten des WPA/WPA2-Hotspots setzen. Die App zeigt den Code und die Zugangsdaten nach der Anmeldung unter **Terminal und Gastlinks** an. Bei geändertem WLAN-Passwort die Startumgebung aktualisieren und die App neu starten.

Für echten Betrieb Kamera auf JPEG/Einzelbild, USB-Verbindung und Auslösen ohne Karte gemäß [Kamera-PoC](../poc/camera/README.md) vorbereiten. Keine weiteren Kameraprogramme parallel öffnen. Tablet und Linux-Rechner müssen im selben dafür vorgesehenen WLAN bzw. miteinander erreichbaren lokalen Netz sein. Beispiel:

```bash
pip install gphoto2==2.6.4
python -m app.fotobox --camera eos --host 0.0.0.0 \
  --public-url http://192.168.4.1:8000 --data data
```

`192.168.4.1` ist **nur ein Beispiel**, durch die tatsächliche, vom Tablet/Handy erreichbare IP ersetzen. Ohne explizite Public URL ist nur lokaler Betrieb vorgesehen. Die Public URL wird zur Erzeugung der QR-Codes benutzt. Eine feste IP/DHCP-Reservierung erleichtert den Dauerbetrieb. Standardport 8000, mit `--port` anpassbar. Passwort nicht als Kommandozeilenargument oder im Git speichern; für dauerhafte Installation aus einer geschützten Umgebungsdatei/einem Dienst laden.

### Lokal getestetes Fotobox-WLAN

Der Edimax EW-7811Un mit `rtl8192cu` betreibt den NetworkManager-Hotspot **Fotobox**. Für das SM-T530 wurden 2,4 GHz auf Kanal 1 und WPA2-PSK (RSN) mit AES/CCMP und deaktiviertem PMF verwendet. Der Hotspot hat fest `10.42.42.1/24` und vergibt Adressen per DHCP. Die interne WLAN-Schnittstelle des Rechners bleibt im Heimnetz.

In diesem Aufbau läuft der Server mit `--host 0.0.0.0 --public-url http://10.42.42.1:8000`. Nach dem Verbinden ist die Administration unter [10.42.42.1:8000/admin](http://10.42.42.1:8000/admin) erreichbar. Für das Tablet den vollständigen Terminal-Link einschließlich des Schlüssels hinter `#` aus der Administration übernehmen. Geheimnisse bleiben in der lokalen Startumgebung.

## Bedienung

1. Admin-Seite öffnen und anmelden. Event anlegen oder auswählen.
2. Countdown, Anzahl und Abstand der Serienbilder sowie Vorschauzeit konfigurieren.
3. Terminal-Link auf dem SM-T530 öffnen oder einmalig in der [Android-App](../app/fotobox/android/README.md) speichern. Die App öffnet die Ansicht beim Start im Vollbild und hält das Display wach. Optional eine Kiosk-PIN setzen und die Android-Anheftung bestätigen.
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

- `app/fotobox/camera.py`: EOS-Adapter mit Python-Bindings für libgphoto2 und austauschbare Simulation. Der Worker hält eine USB-Sitzung offen und aktiviert den Sucher für aufeinanderfolgende Vorschaubilder einmal. Für Aufnahme und Download bleibt dieselbe Sitzung offen, während der Live-View kurz aussetzt. Die Kamera speichert jeweils ein JPEG im internen RAM. Fehlgeschlagene Auslösungen werden nicht automatisch wiederholt.
- `app/fotobox/controller.py`: exklusiver Kamera-Worker, Zustände Verbindung → bereit → Countdown → Aufnahme/Transfer → Vorschau → bereit (bzw. Fehler/Wiederverbindung). Serienabstände liegen **nach** dem Transfer des vorherigen Fotos; keine parallele USB-Steuerung. Motion-Detection auf kleinem Graustufenbild 80 × 60, kein OpenCV oder KI. Kamera-/Datei-I/O außerhalb der Zustands-Sperre.
- `app/fotobox/store.py`: Dateisystem und atomare JSON-Metadaten. SQLite erst bei tatsächlichem Zusatzbedarf. Keine kontinuierliche Livebild-Speicherung, kein Cloud-Upload.
- `app/fotobox/web.py`: FastAPI-Schnittstellen, rollenbezogene Zugriffsschlüssel, QR-Erzeugung, HTML/Dateiauslieferung. Admin muss explizit Gastzugänge freigeben.
- `app/fotobox/static/`: vier schlanke Browseransichten (Terminal, Fernbedienung, Galerie, Admin), ES5/HTML/CSS und XMLHttpRequest. Kein WebSocket, kein JS-Framework, keine externen Schriftarten oder Bibliotheken. Status per Polling, kleines JPEG bei neuem Frame. Zielrate konfigurierbar 1–10 FPS (Standard 3); tatsächliche Vorschaugeschwindigkeit hängt von Kamera, USB und Tablet ab. Keine Echtzeit-Garantie für Countdown bei langsamem Kamerazugriff.
- `app/fotobox/__main__.py`: Start einer Instanz, Sim/EOS-Auswahl, lokale/LAN-Basisadresse und Passwort über die Startumgebung. `python -m app` bleibt als bisheriger Einstieg verfügbar. Pro EOS läuft ein Kamera-Worker.
- `app/fotobox/android/`: Android-Terminal mit WebView, dauerhaft wach gehaltenem Bildschirm, Vollbild und optionalem PIN-Ausstieg aus der Android-Anheftung. Das Terminal kann die freigegebene Galerie auf demselben Server öffnen. Die Android-Zurück-Taste führt von dort zur Aufnahme.
- Auf dem Android-Startbildschirm zeigt das Widget **Fotobox-Status** Akkustand, Ladezustand, WLAN und Tablet-IP. Tippen aktualisiert die Werte sofort. Die Anzeige und die manuelle Aktualisierung wurden am SM-T530 geprüft.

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

Am 31.12.2026 lieferte die EOS 600D auf dem AO722 drei JPEG-Vorschaubilder über eine offene USB-Sitzung. Der Sucher blieb zwischen den Abrufen aktiv und wurde beim Schließen der Sitzung abgeschaltet. Im anschließenden lokalen Praxistest wurden Einzelbild, Serie und Rückkehr zum Livebild sowie Android-Vollbild, Galerie mit Rückweg und PIN-Ausstieg bestätigt. Der WLAN-QR-Code wurde im Adminbereich mit den aktiven Hotspot-Daten geprüft.

Offen sind der Dauerbetrieb, der Wiederanlauf nach einer USB-Unterbrechung, Messungen auf dem Raspberry Pi und die Erprobung der Bewegungserkennung unter Veranstaltungsbedingungen.
