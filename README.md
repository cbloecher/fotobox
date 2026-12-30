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

Die Anwendung liegt unter `app/`; der alte Kamera-PoC bleibt unverändert. Einzel-/Serienaufnahme, Livebild, Galerie, Administration, QR-Download, Smartphone-Fernauslösung und optionaler Automatikmodus sind mit simulierter Kamera implementiert. Die echte EOS 600D und das SM-T530 sind **noch nicht praktisch abgenommen**.

### Schnellstart (Simulation, ohne Kamera)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
read -rsp 'Admin-Passwort (mind. 12 Zeichen): ' PHOTOBOX_ADMIN_PASSWORD; echo
export PHOTOBOX_ADMIN_PASSWORD
python -m app --camera sim
```

Im Browser `http://127.0.0.1:8000/admin` öffnen, anmelden und den Terminal-Link öffnen.

### Kamera und Tablet im WLAN

```bash
sudo apt install gphoto2
python -m app --camera eos --host 0.0.0.0 --public-url http://192.168.4.1:8000
```

IP-Adresse durch die tatsächlich vom Tablet erreichbare LAN-IP des Linux-Rechners ersetzen. Nur im vorgesehenen lokalen Netz betreiben. Der Admin-Link befindet sich an derselben Basisadresse unter `/admin`.

[Betrieb, Architektur, Tests und offene Hardware-Abnahme](docs/implementation.md).

