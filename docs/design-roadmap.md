# Fotobox – Designentscheidungen und Entwicklungsstufen

Stand: 2026-12-30. Planung einer eigenen schlanken Anwendung für private Feiern.
Die nachfolgende Roadmap beschreibt Anforderungen, keine bereits implementierten Funktionen.

## Ausgangslage und Abgrenzung

- Canon EOS 600D per USB/PTP und gPhoto2; zunächst JPEG-Aufnahmen.
- Linux-Entwicklungsrechner o722 (Acer Aspire One 722); Zielplattform Raspberry Pi 4 mit 4 GB RAM.
- Samsung Galaxy Tab 4 SM-T530 (Android 5.0.2) als bevorzugtes vorhandenes Touchterminal. Das zuvor ausgewählte Waveshare-HDMI-Touchdisplay bleibt eine Alternative, ist keine Voraussetzung.
- Tablet und Smartphones sind Browser-Clients; Kamera, Speicherung, Aufnahmesteuerung und Bildverarbeitung laufen auf dem Linux-Rechner.
- Lokaler Betrieb ohne Cloud, ohne native Android-App, ohne Root-Zwang und ohne Internetabhängigkeit. Zunächst digitale Fotos ohne Drucker.
- Keine allgemeine Kamerakompatibilität oder aufwendige Plugin-Architektur: Die vorhandene Hardware ist der Ausgangspunkt. Erweiterungen dürfen wartbar bleiben, sollen aber nicht die einfache Lösung verteuern oder verzögern.

## Vorarbeiten: Kamera-PoC und Testnachweise

Der bestehende [USB-Kamera-PoC](../poc/camera/README.md) bleibt eigenständig erhalten und ist die technische Grundlage für die Anwendung. Nicht blind neu entwickeln: zuerst Code, Testfälle und Erkenntnisse auswerten. CLI-Tests bleiben auch später für die isolierte Hardwarediagnose nützlich.

| Nachweis | Stand |
|---|---|
| [Testplanung und Dokumentation vom 23.12.](https://github.com/cbloecher/fotobox/commit/ff8d23f097eb678abc27c5b9605066126364f8ba) | Enthält Kameraerkennung, Konfiguration, Aufnahme ohne SD-Karte, Preview, MJPEG, Wiederholbarkeit und Hardware-Abnahmeliste. |
| [Implementierung vom 23.12.](https://github.com/cbloecher/fotobox/commit/1c655b545d57bab173106e3074984e60157b2357) | CLI-Kamerasteuerung über gPhoto2; eindeutige Ausgabe, Fehlerbehandlung. |
| [Offline-Tests vom 23.12.](https://github.com/cbloecher/fotobox/commit/52f0399ac1a2916b9f5b3aeb23a793e2046271d9) | Zehn automatisierte Tests mit simulierten Kameraantworten und Dateierzeugung. |
| Wiederholung am 30.12.2026 | Unveränderter PoC- und Testcode von main, Stand 52f0399: 10/10 Tests bestanden (Python unittest, 0,014 s); keine angeschlossene Kamera, keine echte PTP-Kommunikation. Reproduzierbar mit `python3 -m unittest discover -s poc/camera -v`. |
| Reale Hardware auf o722 | Im Repo kein ausgefülltes Hardware-Abnahmeprotokoll und keine tatsächlichen Messwerte gefunden. Frühere lokale Codex-Hardwareläufe, sofern vorhanden, nachtragen; nicht als bestanden behaupten. |

Abgedeckt durch die Offline-Tests: fehlendes gPhoto2, Timeout, USB-/Prozessfehler, fehlende/mehrdeutige Kamera, RAM-Aufnahmeziel, drei nummerierte Downloads, kein Download, kein Auslösen ohne RAM-Ziel, Preview und begrenzte Liveaufnahme.

Noch zu sichern: tatsächliche Kamerakonfiguration, Befehle und Beobachtungen, Aufnahme- und Transferdauer, Preview-Auflösung/FPS, Wechsel Livebild → Aufnahme → Livebild, Wiederanlauf nach Fehlern. Für spätere reale Testläufe ein Protokoll unter `poc/camera/` mit Datum, Hardware/Softwareversionen, Testfall, Ergebnis (bestanden/fehlgeschlagen/nicht geprüft), Messwerten, Abweichungen und Folgeschritten ergänzen. Kein Hochladen privater Fotos, Seriennummern oder unnötiger Rohdiagnosen in das öffentliche Repo.

## Produktfunktionen

### Kern (MVP)

- Livebild am Touchterminal und große Auslösetaste.
- Konfigurierbarer Countdown mit sichtbarer Rückmeldung.
- Einzelaufnahme, automatische USB-Übertragung, lokale Speicherung getrennt nach Veranstaltung, Foto-Vorschau und Rückkehr zur Aufnahmebereitschaft.
- Kameraverbindungs- und Betriebsstatus anzeigen; Fehler verständlich melden und Kamera automatisch wieder verbinden, ohne unkontrolliert erneut auszulösen.
- Eine zentrale Aufnahmesteuerung für sämtliche Auslösequellen.

### Priorisierter Ausbau

- Fotogalerie (kleine Vorschaubilder, Original erst bei Download).
- Separate Administrationsoberfläche: Event auswählen/anlegen, Einstellungen, Betriebsstatus und Modusfreigaben.
- Foto-Download über QR-Code auf dem Smartphone im lokalen Netzwerk.
- Serienaufnahme und unbeaufsichtigter Automatikbetrieb als besondere Entwicklungsziele.
- Smartphone-Fernauslösung als eigener priorisierter Ausbauschritt.

### Aufnahmemodi

| Modus | Ablauf | Zugriff |
|---|---|---|
| Einzel | Auslösetaste → Countdown → Foto → Vorschau → bereit | Gäste am Tablet |
| Serie | Auslösen → Countdown → mehrere Einzelbilder mit konfigurierbarem Abstand → Vorschau → bereit | Gäste am Tablet; Admin konfiguriert Anzahl/Abstand |
| Automatik | Bewegung im Livebild → Schwellenwert/Mindestdauer erfüllt → Countdown → eine oder mehrere Aufnahmen → Sperrzeit → erneute Beobachtung | Ausschließlich durch Admin aktivierbar |
| Smartphone-Fernauslösung | QR-Code bzw. Link öffnen → freigegebene Auslösung anfordern → derselbe Einzel-/Serienablauf | Optional durch Admin für die Veranstaltung freigegeben |

Serienbilder einzeln in Originalqualität sichern. Collagen sind später optional; sie ersetzen niemals die Originale. Der Automatikmodus nutzt sensor-/kameraseitige Livebilder serverseitig (zunächst einfache Bewegungserkennung statt KI oder Gesichtserkennung), konfigurierbare Empfindlichkeit, Mindestdauer, Sperrzeit, Bildzahl, Countdown und optionales akustisches Signal. Er ist standardmäßig deaktiviert und muss sichtbar als aktiv erkennbar sein. Keine Auslösung während laufender Aufnahme oder Wiederverbindung. Keine dauerhafte Speicherung von Livebild-Frames. Gäste sollen über automatische Aufnahmen informiert sein. Stoppen muss jederzeit durch Admin möglich sein.

### Smartphone-Fernauslösung (Entwurf)

- Kleine mobiloptimierte Webseite, kein App-Download. Gast verbindet sich mit lokalem Veranstaltungs-WLAN und scannt einen separaten QR-Code für die Fernbedienung.
- Große Taste zum Auslösen; Status/Countdown der Fotobox auf dem Smartphone und dem Tablet synchronisieren. Optional später eine reduzierte Livevorschau, aber für die erste Version nicht notwendig.
- Smartphone steuert nicht direkt die Kamera, sondern dieselbe serverseitige Aufnahmefunktion wie das Tablet. Admin kann Fernbedienung deaktivieren, Codes erneuern und wahlweise Einzel-/Serienmodus freigeben.
- QR-Code zur Fernbedienung und QR-Code zum Foto-Download sind unterschiedliche Funktionen. Beschränkte, veranstaltungsgebundene Zugriffsfreigaben; kein Admin-Zugriff über Gast-Link. Keine Internetfreigabe als Standard.
- Parallel eintreffende oder doppelt übermittelte Auslöser während Countdown, Aufnahme oder Sperrzeit werden abgewiesen, nicht aufgestaut. Nutzer sehen „beschäftigt“; keine unerwarteten Doppelaufnahmen.
- Lokales WLAN, QR-Erreichbarkeit, Zugriffstrennung und Verhalten beim Verbindungsverlust am echten Tablet/Smartphone im PoC prüfen.

## Architektur und minimale Client-Anforderungen

Vorgesehener Technikansatz (in frühen PoCs validieren): Python-Backend, FastAPI oder vergleichbar leichtgewichtiger HTTP-Server; gPhoto2/libgphoto2 für Kamerazugriff. HTML/CSS/JavaScript ohne schweres Frontend-Framework auf dem Tablet. Derselbe Server liefert die statischen Oberflächen für Terminal, Admin, Smartphone und Galerie. Dateisystem für Originale, Vorschaubilder und Metadaten; SQLite nur bei tatsächlichem Zusatzbedarf.

- Zielbrowser ist das vorhandene SM-T530. Keine vorausgesetzte moderne Javascript-Syntax, PWA oder aktuelle Web-API. Große Touchflächen, Vollbild soweit Browser möglich. Kein Root erforderlich. Browser/Kiosk-Lösung und konkrete Fähigkeiten auf dem Gerät im PoC verifizieren.
- Livebild als kleiner MJPEG-Stream oder regelmäßig erneuertes JPEG, zunächst 640 × 480 Pixel und 5–10 FPS als konfigurierbare Zielwerte, nicht als bereits gemessene Leistung. Fallback auf JPEG-Einzelbilder und reduzierte Bildrate bei Bedarf.
- Steuerung und Status über kleine HTTP-Anfragen; WebSocket nur sofern Verbindung und Browser-Kompatibilität sicher sind, sonst einfaches Status-Polling. Countdown wird serverseitig geführt; Client zeigt ihn an. Keine Videodekodierung oder Bildanalyse durch eine zusätzliche JavaScript-Bibliothek auf dem Tablet.
- Der Kamera-Service besitzt exklusiv die Kamera/PTP-Sitzung. Kein konkurrierender Gerätezugriff durch Clients, Motion-Detection oder mehrere gPhoto2-Prozesse. Übergang zwischen Livebild und Fotoaufnahme explizit koordinieren; dauerhafte libgphoto2-Sitzung erst nach Vergleich mit CLI-Ansatz festlegen.
- Serverzustände mindestens: nicht verbunden, bereit (Livebild), Countdown, Aufnahme/Transfer, Vorschau, Fehler/Wiederverbindung. Aufnahmeserie belegt dieselbe Ressource bis zum Abschluss. Verbindungsverlust darf keinen stillen erneuten Auslösevorgang bewirken.
- Übertragene Dateien erst als erfolgreich veröffentlichen, wenn vollständig gespeichert und plausibilisiert. Eindeutige Bild-/Event-IDs, keine Überschreibungen. Ablage unter separatem Datenverzeichnis außerhalb des versionierten Codes.
- Admin von Gästezugängen trennen; Server nur im vorgesehenen Netz betreiben. Sichtbarkeit und Download-Freigaben je Veranstaltung einstellen. Keine private Bild-/Konfigurationsdaten im Git-Repo.

## Entwicklungsstufen und Abnahme

| Stufe | Umfang | Abnahme |
|---|---|---|
| 0 – Hardware-PoC | Bestehende Kamera-PoCs und frühere Codex-Ergebnisse auswerten; EOS 600D, o722, USB-Übertragung, Livebild, Fehlerverhalten und Tab-Browser praktisch verifizieren. | Dokumentiertes Protokoll inkl. echten Messwerten; realer Wechsel Livebild/Fotografieren/Livebild, drei vollständige Originalfotos, Ausfall und Wiederanlauf; einfacher Tablet-Webtest. |
| 1 – MVP | Zentrale Kamera-/Aufnahmelogik, lokale HTTP-App, Livebild, Einzelbild und Countdown, Vorschau, Eventablage, Status und USB-Wiederverbindung. | End-to-End auf o722 und SM-T530; wiederholte Touch-Auslösung, vollständige Fotos, definierter Fehlerzustand und kein Doppeltrigger. Danach Zielplattform Pi 4 prüfen. |
| 2 – Betriebsfunktionen | Galerie, Admin, Eventverwaltung, QR-Download. | Original und Thumbnail unterschieden, Gast- und Adminzugriff getrennt; QR-Download auf Smartphone im lokalen Netz getestet. |
| 3 – Serienmodus | Gast wählt Einzel/Serie, Admin definiert Anzahl/Abstand. | Alle Einzelbilder einer Serie separat gespeichert; Abbruch/Teilfehler sichtbar; keine überlappenden Sequenzen. |
| 4 – Smartphone-Fernbedienung | QR-gestützter Zugang zum gleichen Einzel-/Serienablauf, geteilte Betriebs-/Countdownanzeige. | Handy und Tablet gleichzeitig getestet; doppelte und nicht autorisierte Auslöser abgewiesen; keine Installation. |
| 5 – Automatikmodus | Serverseitige Bewegungserkennung im Livebild, Schwellenwerte, Countdown, Sperrzeit, optional Serienmodus. | Reale Bewegungsszenarien, Stillstand, Fehlauslösungen, Lastmessung, Sperrzeit, manueller Stopp; keine zusätzlichen Kamera-Zugriffe. |
| Später, optional | Individuelle Rahmen/Overlays, Collagen, Drucker, KI-Bildbearbeitung, weitere Kamera-/Hardwaremodelle. | Je nach praktischem Bedarf; nicht Voraussetzung für private Feiern. |

Die Reihenfolge sichert zunächst zuverlässige Kameraansteuerung und Tablet-Kompatibilität. Fernbedienung nutzt bewusst die in Stufe 1 entstehende Aufnahmelogik; Detailentscheidungen zu Serverbibliothek, Kiosk-Browser, Pairing und Bewegungsalgorithmus erfolgen anhand der PoCs.

## Repo-Struktur

```text
README.md                 Projektüberblick
docs/
  design-roadmap.md        Design und Entwicklungsstufen (dieses Dokument)
poc/
  camera/                  vorhandene Kamera-Experimente, Tests und Ergebnisse
app/                       später die eigentliche Fotobox-Anwendung
  ...                      Struktur bei Implementierungsbeginn festlegen
tests/                     später Anwendungs-/Integrationstests
```

Kein zweites Repository nötig. `poc/` bleibt für reproduzierbare Experimente und Erkenntnisse bestehen; neue Anwendungsentwicklung beginnt unter `app/`. Noch keine leeren Gerüste anlegen. Die Trennung ist organisatorisch, nicht als Verpflichtung zu mehreren deploybaren Diensten zu verstehen.
