# EOS 600D am Acer AO722 · Fokus und Blitz über USB

Am 23.12.2026 unter Debian 13 getestet. Die Kamera war per USB/PTP verbunden, Photobooth-App beendet. Die Messung nutzte die Python-Bindings gphoto2 2.6.4 und Pillow aus der lokalen App-Umgebung. Die abschließende Kontrolle erfolgte mit dem Systemprogramm gphoto2 2.5.28.

**Ergebnis.** Der Fokusmotor bewegte sich in beiden Richtungen. Der Autofokus korrigierte eine absichtliche Verstellung. Nach dem Aufklappbefehl löste der Blitz bei einem Foto aus. Der mechanische Öffnungszustand war über die ausgelesenen Statusfelder nicht erkennbar.

## Ausgangslage und Wiederholung

1. Andere Kameraprogramme beenden. Kamera auf M, Objektiv auf AF, One Shot, Einzelbild, großes JPEG, Internal RAM, ISO Auto, f/5,6 und 1/125 s einstellen. Für den Fokus ein ruhendes, kontrastreiches Motiv verwenden und Licht und Bildausschnitt konstant halten.
2. In einer durchgehenden USB-Sitzung Livebild mit `viewfinder=1` einschalten. Für AF `autofocusdrive=1` setzen, zwei Sekunden warten und mit `autofocusdrive=0` freigeben. Für die einzelnen Fokusbewegungen jeweils einmal `manualfocusdrive` mit der unten angegebenen Auswahl setzen.
3. Pro Messpunkt 650 ms warten, fünf Vorschauen (1056 × 704) abrufen und die ersten zwei verwerfen. Für jedes übrige Bild in Graustufen die mittlere Hälfte von Breite und Höhe ausschneiden, Pillow `ImageFilter.FIND_EDGES` anwenden, einen Pixel Rand entfernen und die Varianz der Grauwerte berechnen. Die Tabelle zeigt den Median der drei Varianzen, gerundet. Höhere Werte bedeuten hier mehr Kantendetail. Die Werte hängen vom Motiv ab.
4. Zum Schluss erneut automatisch fokussieren und Livebild mit `viewfinder=0` beenden. Die ursprüngliche mechanische Fokusposition lässt sich so nicht exakt wiederherstellen.

| Reihenfolge | Erster Durchlauf | Zweiter Durchlauf |
|---|---:|---:|
| Autofokus | 3973 | 4070 |
| Near 2 | 2139 | 2238 |
| Far 2 | 3984 | 4076 |
| Noch einmal Near 2 | ausgelassen | 2251 |
| Autofokus | 3978 | 3980 |

Im zweiten Durchlauf erreichte der Autofokus ohne Gegenbefehl wieder etwa 98 % des anfänglichen Kantenwerts. Für die Fotobox ist damit eine Fokussierung vor dem Countdown sinnvoll testbar. Fokuszeit und Trefferquote bei wechselnden Personen und schwachem Licht sind offen.

## Eingebauter Blitz

Vor dem Versuch Blitz schließen und Platz zum Aufklappen lassen. Bei ausgeschaltetem Livebild `popupflash=1` senden, drei Sekunden warten und ein einzelnes Foto aufnehmen. Den Download in derselben Sitzung abschließen.

- Die Kamera akzeptierte den Befehl. Vor und nach dem Befehl meldeten `popupflash` den Wert 2 und `flashcharged` sowie `strobofiring` jeweils 0. Die drei Sekunden waren eine Wartezeit im Test, keine gemessene Ladezeit.
- Das JPEG ließ sich mit 5184 × 3456 Pixeln dekodieren. EXIF meldete Blitzwert 9 (Blitz ausgelöst), ISO 400, f/5,6 und 1/125 s.
- Für die Fotobox die Blitzbereitschaft nicht allein aus diesen Statuswerten ableiten. Das Aufklappen wurde nicht unabhängig beobachtet. Ein Vergleich mit geschlossenem Blitz ohne Aufklappbefehl sowie ein Test der Ladezeit bei Serien von Einzelaufnahmen stehen aus.

## Abschlusskontrolle

Der Vergleich mit der Konfigurationsliste des vorangegangenen M-Tests ergab nur Änderungen an Uhrzeit und Auslösezähler. Livebild war aus. Photobooth-App blieb beendet. Das Testfoto, die Messprotokolle und die lokale Messroutine liegen außerhalb der Versionsverwaltung unter `artifacts/camera/focus-flash/`.
