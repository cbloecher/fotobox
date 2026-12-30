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

Die geplante Anwendung bleibt im selben Repository unter `app/`; `poc/` bleibt für reproduzierbare Hardware- und Technologieexperimente erhalten. Ziel sind private Feiern mit Einzel- und Serienaufnahme, Galerie, Administration, QR-Download, Smartphone-Fernauslösung und optionalem unbeaufsichtigtem Aufnahmemodus. Der PoC ist keine bereits implementierte Webanwendung.
