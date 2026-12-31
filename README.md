# Fotobox

Selbstgebaute Fotobox für digitale Fotos (zunächst kein Drucker).

## Hardware

- Canon EOS 600D mit Objektiv vorhanden; EF-S 18–55 mm IS II war vorgesehen (genaue Objektivvariante noch verifizieren).
- Erste Entwicklungsplattform: o722 (Acer Aspire One 722, Linux), native Installation.
- Zielplattform: Raspberry Pi 4, 4 GB.
- Bevorzugtes vorhandenes Touchterminal: Samsung Galaxy Tab 4 SM-T530 (Android 5.0.2), als schlanker Browser-Client.
- Alternative: Waveshare 15,6" HDMI LCD (H) mit Gehäuse, SKU 16645 (zuvor vorläufig ausgewählt).
- Dauerstrom für die Kamera (ACK-E8-kompatibel) und diffuses Licht/Studioblitz noch offen.

## PoC 01 – Kamera über USB

[Anleitung, Testplan und Quellen](poc/camera/README.md).

Kein Webserver, keine Docker-Container, keine Python-Zusatzbibliotheken. Der PoC prüft Kamerasteuerung und Bildtransfer zunächst unabhängig von der späteren Bedienoberfläche. Fotos und Diagnoseausgaben nicht ins öffentliche Repository übernehmen.

## Eigene Fotobox-Anwendung

[Designentscheidungen, Entwicklungsstufen und Nachweise der Kamera-Vorarbeiten](docs/design-roadmap.md).

Die Web-App liegt unter `app/fotobox/`. Sie bietet Einzel- und Serienaufnahme, Livebild, Galerie, QR-Freigaben, Smartphone-Fernauslösung und einen optionalen Automatikmodus. Die lokale Kombination aus EOS 600D, Acer AO722 und Galaxy Tab 4 SM-T530 wurde praktisch erprobt.

### Schnellstart (Simulation, ohne Kamera)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
read -rsp 'Admin-Passwort (mind. 12 Zeichen): ' PHOTOBOX_ADMIN_PASSWORD; echo
export PHOTOBOX_ADMIN_PASSWORD
python -m app.fotobox --camera sim
```

Im Browser `http://127.0.0.1:8000/admin` öffnen, anmelden und den Terminal-Link öffnen.

### Kamera und Tablet im WLAN

```bash
sudo apt install gphoto2
pip install gphoto2==2.6.4
python -m app.fotobox --camera eos --host 0.0.0.0 --public-url http://192.168.4.1:8000
```

IP-Adresse durch die tatsächlich vom Tablet erreichbare LAN-IP des Linux-Rechners ersetzen. Nur im vorgesehenen lokalen Netz betreiben. Der Admin-Link befindet sich an derselben Basisadresse unter `/admin`.

[Betrieb, Architektur und Teststand](docs/implementation.md).

### Android-Terminal

Die kleine Android-App öffnet den Terminal-Link im Vollbild, hält das Display wach und unterstützt optional das Anheften mit Kiosk-PIN. [APK bauen und installieren](app/fotobox/android/README.md).

## Hardwaretests

Die [Kamera-Anleitung](poc/camera/README.md) fasst die getesteten Funktionen zusammen. Ausführliche Versuchsprotokolle liegen unter [docs/tests](docs/tests/). Pro Versuch halten wir Datum, Hardware, Softwareversionen, Ausgangswerte, Ablauf, Messwerte, Schlussfolgerungen und offene Fragen fest. Fotos, Seriennummern und rohe Diagnoseausgaben bleiben lokal unter `artifacts/`.

- [23.12.2026 · EOS 600D – Fokusmotor, Autofokus und eingebauter Blitz](docs/tests/2026-12-23-eos-600d-fokus-blitz.md)
- [23.12.2026 · EOS 600D – Abschaltung, Aufwecken und Serienmodus](docs/tests/2026-12-23-eos-600d-standby-serie.md)

## Ideen

- [Farbmessstation für gedruckte und gefärbte Teile](ideas/farbmessung.md) mit der EOS 600D und dem vorhandenen Farbmessgerät als Referenz.
