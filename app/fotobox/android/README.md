# Fotobox-Terminal für Android

Die Android-App zeigt die Kiosk-Seite der Fotobox in einer WebView im Vollbild an und hält das Display wach, solange sie geöffnet ist. Sie unterstützt Android 5.0 (API 21) und neuer. Server und Kamera laufen weiterhin auf dem Fotobox-Rechner.

## APK bauen und installieren

Voraussetzungen sind ein JDK ab Version 17 und das Android SDK mit **Platform 35** und **Build Tools 35.0.0**. Für die Installation per USB zusätzlich ADB und USB-Debugging am Tablet einrichten.

```bash
export ANDROID_SDK_ROOT=/pfad/zum/android-sdk
./build-apk.sh
adb install -r build/Fotobox.apk
```

Der erste Build erzeugt unter `build/development.p12` einen lokalen Entwicklungsschlüssel. Für Updates denselben Schlüssel behalten. Das Build-Verzeichnis gehört nicht ins Repository.

## Einrichtung

1. Tablet mit dem Fotobox-WLAN verbinden.
2. App **Fotobox** öffnen und den vollständigen Terminal-Link aus dem Adminbereich einfügen, einschließlich des Schlüssels hinter `#`.
3. **Terminal öffnen** antippen. Beim nächsten Start verwendet die App den gespeicherten Link direkt.

Der Hotspot **Fotobox** auf `one722` hat die feste Adresse `10.42.42.1/24`. Der Terminal-Link beginnt daher mit `http://10.42.42.1:8000/kiosk#`. Den vollständigen Link aus dem [Adminbereich](http://10.42.42.1:8000/admin) übernehmen. Wenn der Rechner oder nur der Terminal-Schlüssel wechselt, in der Einrichtung den vollständigen Link ersetzen.

## Kiosk-PIN

In der Einrichtung optional eine PIN mit vier bis acht Ziffern eingeben und beim Öffnen die Android-Abfrage zum Anheften bestätigen. Android sperrt dann den normalen Wechsel zu anderen Apps. Zum Entsperren in der Aufnahmeansicht die Android-Zurück-Taste drücken oder innerhalb von drei Sekunden fünfmal oben links auf das Fotobox-Logo tippen. Anschließend die PIN eingeben. Bleibt das PIN-Feld beim Speichern leer, wird die Sperre deaktiviert.

Mit Androids Tastenkombination für das Lösen der Anheftung kann man weiterhin zum System wechseln. Falls das Tablet beim Anheften eine Gerätesperre anbietet, lässt sich dieser Weg zusätzlich mit der Android-Geräte-PIN absichern. Ohne Kiosk-PIN gelangt man mit der Android-Zurück-Taste zur Einrichtung.

## Status-Widget für den Startbildschirm

Eine freie Stelle auf dem Android-Startbildschirm gedrückt halten, **Widgets** öffnen und **Fotobox-Status** auf die Startseite ziehen. Das Widget zeigt Akkustand, Ladezustand, WLAN und Tablet-IP. Ein Tipp aktualisiert die Werte sofort. Android aktualisiert die Anzeige zusätzlich periodisch und bei unterstützten Strom- oder WLAN-Ereignissen. Falls Android den WLAN-Namen für Apps ausblendet, zeigt das Widget den Verbindungszustand und die IP-Adresse.
