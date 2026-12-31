# Kamerabasierte Farbmessung an gedruckten und gefärbten Teilen

**Stand 23.12.2026 · Konzept für eine eigenständige Messstation.** Das vorhandene Farbmessgerät liefert die Referenzwerte für die Kalibrierung und die unabhängige Prüfung. Die Canon EOS 600D soll die Farbe über die gesamte sichtbare Oberfläche erfassen. Ob die Genauigkeit für eine Produktionsfreigabe ausreicht, ist offen.

## Was die Station zeigen soll

- Wie stark weicht ein Teil vom freigegebenen Farbmuster oder einer früheren Charge ab?
- Wo treten Flecken, Schlieren, Druckfehler oder Unterschiede zwischen Rand und Mitte auf?
- Bleibt die Messung stabil, wenn dasselbe Teil erneut eingelegt wird?

Die Bedienperson wählt im Livebild einen Messbereich. Die Station zeigt für diesen Bereich CIELAB-Werte und den Farbunterschied ΔE00 (CIEDE2000) zur Referenz. Eine farbcodierte Karte zeigt lokale Abweichungen. Bei mehrfarbigen Drucken wird jede Fläche mit ihrem eigenen Sollwert verglichen. Eine automatische Gut-/Schlecht-Bewertung folgt erst nach Prüfung gegen die betrieblichen Toleranzen.

## Messaufbau

Die [USB-Tests der Fotobox](../poc/camera/README.md) bestätigen, dass sich Belichtung, Weißabgleich und Aufnahme über USB steuern lassen. Die bisherigen JPEG-Tests belegen noch keine Farbgenauigkeit. Für die Messstation müssen der RAW-Download und die lineare Auswertung der CR2-Dateien geprüft werden.

- Canon EOS 600D mit EF-S 18–55 mm IS II starr montieren. Brennweite, Fokus, Blende, ISO und Belichtungszeit fixieren. Eine Aufnahmelehre soll das Teil reproduzierbar positionieren.
- Fremdlicht abschirmen und die Beleuchtung nach einer definierten Aufwärmzeit betreiben. Beleuchtungs- und Betrachtungswinkel an das Referenzgerät anpassen. Eine Kamera senkrecht zur Probe mit Licht unter 45° kommt infrage, wenn die Referenzgeometrie dazu passt.
- Schwarz-, Grau- und Weißreferenzen zur Kontrolle von Dunkelwert, Drift und Ausleuchtung vorsehen. Bei Glanz die Wirkung von Polarisationsfiltern getrennt prüfen. Schatten, Reflexe und gekrümmte Flächen können wie Farbfehler aussehen.
- Zunächst mit ebenen, matten Proben beginnen. Strukturierte, glänzende oder gekrümmte Teile anschließend getrennt bewerten.

## Kalibrierung mit dem vorhandenen Farbmessgerät

1. **Messbedingungen festhalten.** Gerät nach Herstellervorgabe kalibrieren. Modell, Messgeometrie, Messöffnung, Normlichtart, Beobachter und Glanzbehandlung protokollieren. Für alle Vergleiche dieselben Bedingungen verwenden.
2. **Proben auswählen.** Als erste Größenordnung 50–100 repräsentative Muster aus der eigenen Produktion einplanen. Neutraltöne, helle und dunkle Farben, relevante Materialien und Chargen abdecken. Weitere Teile ganzer Chargen vorab für die unabhängige Prüfung zurücklegen.
3. **Messorte zuordnen.** Auf jedem Teil dieselbe Stelle mit beiden Systemen erfassen. Der Bildausschnitt soll Lage und Größe der Messöffnung entsprechen. Proben-ID, Messposition und Orientierung speichern.
4. **Rohwerte gewinnen.** Unter konstantem Licht mehrfach aufnehmen. Schwarzpegel und ungleichmäßige Ausleuchtung korrigieren, überbelichtete Bereiche kennzeichnen und lineare RGB-Mittelwerte sowie Streuung je Messfläche bestimmen.
5. **Modell anpassen.** Zuerst eine lineare Abbildung von Kamera-RGB nach CIE XYZ prüfen. Daraus mit dem passenden Referenzweiß CIELAB berechnen. Liefert das Messgerät nur Lab, die Referenzwerte mit demselben Weißpunkt in XYZ umrechnen. Komplexere Modelle nur übernehmen, wenn sie bei unabhängigen Proben besser abschneiden.
6. **Gültigkeitsbereich prüfen.** Für gedruckte und gefärbte Teile getrennt auswerten. Verschiedene Pigmente können trotz ähnlicher Kamera-RGB-Werte unterschiedliche Referenzwerte ergeben. Bei Wechsel von Licht, Optik oder Material die Kalibrierung erneut prüfen.

Eine Graukarte hilft beim Neutralabgleich. Für die Zuordnung der Farbwerte werden zusätzlich die farbigen, mit dem Referenzgerät vermessenen Proben benötigt.

## Erster Versuch und Bewertung

Zunächst dieselbe Probe zehnmal aufnehmen, anschließend zehnmal neu einlegen und messen. So lassen sich Schwankungen der Aufnahme und der Positionierung getrennt beurteilen. Auch das Referenzgerät mehrfach am selben Messort einsetzen.

| Messgröße | Vorläufiges Entwicklungsziel |
|---|---|
| Wiederholpräzision bei unveränderter Lage | Mittleres ΔE00 der Wiederholungen zum Lab-Mittelwert der Probe unter 0,5 |
| Übereinstimmung mit dem Referenzgerät | Mittleres ΔE00 auf zurückgehaltenen Prüfproben unter 2 |

Diese Werte sind Vorschläge. Es liegen noch keine Messreihen oder vereinbarten Abnahmegrenzen vor. Zusätzlich das 95. Perzentil, die größte Abweichung und die Ergebnisse je Material und Farbgruppe ausweisen. Besonders wichtig sind Fehlentscheidungen nahe der späteren Toleranzgrenze.

Für den CSV-Export pro Messung Proben-ID, Charge, Material, Zeitpunkt, Messort, Geräteeinstellungen, Kalibrierversion, Referenz-Lab, Kamera-Lab und ΔE00 vorsehen. Rohbilder und betriebliche Messdaten bleiben lokal unter `artifacts/farbmessung/`.

## Vor dem Aufbau klären

- Welches Referenzgerät steht zur Verfügung und welche Messwerte kann es exportieren?
- Welche Druckverfahren, Färbungen, Materialien und Oberflächen sollen zuerst geprüft werden?
- Welche Toleranzen und welche Farbabstandsformel gelten heute in der Produktion, etwa ΔE76 oder ΔE00?
