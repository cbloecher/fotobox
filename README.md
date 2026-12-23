# Fotobox

Selbstgebaute Fotobox für digitale Fotos (zunächst kein Drucker).

## Hardware

- Canon EOS 600D mit Objektiv vorhanden; EF-S 18–55 mm IS II war vorgesehen (genaue Objektivvariante noch verifizieren).
- Erste Entwicklungsplattform: o722 (Acer Aspire One 722, Linux), native Installation.
- Zielplattform: Raspberry Pi 4, 4 GB.
- Touchdisplay: Waveshare 15,6" HDMI LCD (H) mit Gehäuse, SKU 16645, vorläufig ausgewählt.
- Dauerstrom für die Kamera (ACK-E8-kompatibel) und diffuses Licht/Studioblitz noch offen.

## PoC 01 – Kamera über USB

[Anleitung, Testplan und Quellen](poc/camera/README.md).

Kein Webserver, keine Docker-Container, keine Python-Zusatzbibliotheken. Der PoC prüft Kamerasteuerung und Bildtransfer zunächst unabhängig von der späteren Bedienoberfläche. Fotos und Diagnoseausgaben nicht ins öffentliche Repository übernehmen.
