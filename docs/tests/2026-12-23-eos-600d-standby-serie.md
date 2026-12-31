# EOS 600D am Acer AO722 · Abschaltung und Serienaufnahmen

Versuchsstand vom 23.12.2026 unter Debian 13. Photobooth-App war beendet. Die Kamera stand auf M, Livebild aus, JPEG Large Fine, Aufnahmeziel Internal RAM. Für die Abfragen kamen gphoto2 2.5.28 und die Python-Bindings 2.6.4 zum Einsatz.

## Abschaltung und Aufwecken

| Versuch | Beobachtung |
|---|---|
| Kamera im Ruhezustand | Weder Linux noch die gphoto2-Geräteerkennung fanden die Canon. Ein halber Druck am Gehäuse reichte laut Bediener zum Aufwecken. |
| Abschaltzeit ändern | `autopoweroff` meldete 30. Sowohl 60 als auch 0 wurden mit PTP Device Busy (0x2019) abgelehnt. Nach beiden Versuchen weiterhin 30. |
| USB-Sitzung geschlossen, dann nur Linux-Geräteliste beobachtet | Nach 31,66 s war die Canon bei eingestelltem Wert 30 nicht mehr am Bus. Auch die anschließende gphoto2-Erkennung blieb leer. |
| USB-Sitzung 42 s geöffnet, keine aktiven Abfragen | Die Canon blieb am USB-Bus. Der Versuch mit `Press Half` über die Python-Bindings scheiterte mit Fehler −6. |
| Erneute Sitzung mit dem Systemprogramm | `Press Half` und `Release Half` wurden akzeptiert. Die Kamera war zu diesem Zeitpunkt bereits erreichbar. Das beweist kein Aufwecken aus dem abgeschalteten Zustand. |
| Abschaltung am Gehäuse auf „Aus“ gestellt | `autopoweroff=0`. Nach 70,42 s ohne offene PTP-Sitzung war die Canon durchgehend unter derselben USB-Gerätenummer sichtbar. Eine neue Sitzung bestätigte Wert 0 und Einzelbild. Ein Langzeittest steht aus. |

Für den stationären Betrieb empfiehlt [Canon in der USB-Anleitung](https://www.canon.com.au/support/sims-content?cid=AF5EA855396942E691B0D0E1D02EE0B9&pid=cc93bfd26c0841ab978f821db8952202) das Netzadapter-Kit ACK-E8 und die separate Einstellung „Automatische Abschaltung → Aus“ im Kameramenü. Der [LCD-Monitor kann nach 30 Minuten trotzdem ausgehen](https://gdlp01.c-wss.com/gds/7/0300008087/03/EOS_600D_Instruction_Manual_EN.pdf#page=167). Netzbetrieb wurde hier nicht gemessen.

## Serienmodus und direkter Download

Im ersten Versuch meldeten die EXIF-Daten beim ersten Foto einen ausgelösten Blitz. Die Messroutine stoppte und stellte den Antrieb auf Einzelbild zurück. Die Aufnahme gehört nicht zur Messung ohne Blitz.

### Fünf Fotos ohne Blitz

Nach dem Einklappen des Blitzes wurde der Antrieb in einer einzigen PTP-Sitzung von `Single` auf `Continuous` gestellt. Pro Foto folgten `trigger_capture()`, Warten auf `GP_EVENT_FILE_ADDED`, Download aus dem Kameraspeicher und eine EXIF-Blitzprüfung. Danach startete die nächste Aufnahme ohne zusätzliche Pause. Die Zeiten stammen von der monotonen Uhr des Acer und beziehen sich auf den ersten Auslösebefehl.

| Bild | Befehl ab Start (s) | Datei gemeldet (s) | Lokal gespeichert (s) |
|---|---:|---:|---:|
| 1 | 0,000 | 1,253 | 1,332 |
| 2 | 1,471 | 2,757 | 2,879 |
| 3 | 2,905 | 4,113 | 4,170 |
| 4 | 4,181 | 5,400 | 5,450 |
| 5 | 5,464 | 6,765 | 6,803 |

Alle fünf JPEGs waren verschieden, vollständig dekodierbar und jeweils 5184 × 3456 Pixel groß. Die Dateien umfassten insgesamt 28.832.766 Bytes. EXIF-Blitzwert 16 bei allen Bildern bestätigt, dass der Blitz ausblieb. Der Antrieb wurde auf `Single` zurückgestellt.

Für diesen Ablauf ergeben sich rund 0,73 Bilder/s einschließlich Speicherung. Fünf separate Befehle mit jeweiligem Download messen den Durchsatz der Fotobox. Der folgende Versuch misst die Serienrate bei gehaltenem Auslöser.

### Durchgehend gedrückter Auslöser mit anschließendem Download

Gleicher Aufbau, M, 1/125 s, Blitz eingeklappt. In einer PTP-Sitzung den Antrieb auf `Continuous` stellen. Über die Python-Bindings bei `eosremoterelease` einmal `Press Full AF` senden. Nach Rückkehr des Befehls 1,5 s warten und im Aufräumpfad `Release Full`, dann `Release Half` senden. Erst jetzt die Dateiereignisse auslesen und die JPEGs herunterladen. Zum Schluss den Antrieb auf `Single` zurückstellen und zurücklesen. Das Systemprogramm gphoto2 verwendet teilweise andere Befehlsnamen.

| Bild | Belichtung relativ zum ersten Foto laut EXIF (s) | Lokal gespeichert ab erstem USB-Befehl (s) |
|---|---:|---:|
| 1 | 0,00 | 2,311 |
| 2 | 0,27 | 2,696 |
| 3 | 0,54 | 3,050 |
| 4 | 0,82 | 3,440 |
| 5 | 1,09 | 3,982 |
| 6 | 1,37 | 4,331 |

Die Belichtungsabstände stammen aus `DateTimeOriginal` und `SubSecTimeOriginal`. Die Speicherzeiten wurden mit der monotonen Uhr des Acer gemessen. Der erste USB-Befehl kehrte nach 0,203 s zurück, beide Freigabebefehle waren nach 1,742 s abgeschlossen. Die Zeit bis zur letzten Datei enthält weder die anschließende Wartezeit auf weitere Ereignisse noch die Bildprüfung.

Alle sechs JPEGs ließen sich mit 5184 × 3456 Pixeln dekodieren, hatten unterschiedliche SHA-256-Prüfsummen und EXIF-Blitzwert 16. Die Kamera bestätigte danach Einzelbild. Aus fünf Intervallen in 1,37 s ergeben sich 3,65 Bilder/s während der Aufnahme. Einschließlich Speicherung erreichte der Versuch 1,39 Bilder/s gegenüber 0,73 bei getrennten Befehlen. Die ersten fünf Dateien lagen nach 3,982 statt 6,803 s vor.

Für schnelle Bewegungen eignet sich das Gedrückthalten. Die Anzahl ist zeitgesteuert und kann schwanken. Für exakt fünf geplante Posen bleiben einzelne Auslösebefehle besser kontrollierbar. Der Versuch belegt keine dauerhaft erreichbare Rate für längere Serien oder Blitzbetrieb.
