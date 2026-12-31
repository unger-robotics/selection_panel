# Selection Panel in FreeCAD

[Projektübersicht](../README.md) · [Kraftsimulation starten](https://www.messlabor.cloud/selection-panel-simulation.html) · [Film ansehen (13 s)](https://www.messlabor.cloud/assets/selection-panel-film.mp4) · [FEM-Ergebnisse](#was-gerechnet-ist)

Das parametrische Modell zeigt den [Lochraster-Prototyp mit zehn Kanälen, Rev. 1.4](../stromlaufplan-leiterplatine/Prototyp10/).
Die Europakarte steht auf vier Schrauben M3×30. Ihre Oberseite liegt 30 mm über dem Tisch.
Die Geometrie aller Ableitungen stammt aus [Selection-Panel.FCStd](Selection-Panel.FCStd?raw=true).
Auch Tisch und Kraftpfeil sind dort als Hilfskörper angelegt.

[![Standbild aus dem Blender-Film mit dem Kraftpfeil auf Taster 7 und leuchtender LED](../docs/images/panel-blender.jpg)](https://www.messlabor.cloud/assets/selection-panel-film.mp4)

## Dateien und Einstieg

Für den ersten Versuch genügt ein Browser mit WebGL 2. Öffne die [Simulation](https://www.messlabor.cloud/selection-panel-simulation.html),
drücke Taster 6 und ändere die Kraft. Das Modell zeigt gleichzeitig den Schaltzustand,
die Durchbiegung und die zusätzlichen Kräfte an den vier Schrauben.
Für die Offline-Nutzung speichere die [HTML-Datei](Simulation/Selection-Panel-Simulation.html)
über „Download raw file“ oder öffne sie direkt aus dem geklonten Repository.

| Datei | Wozu |
|-------------------------------------------|--------------------------------------------------|
| [FreeCAD-Modell](Selection-Panel.FCStd?raw=true) | Maße, Bauteile, zwei TechDraw-Blätter und zwei FEM-Analysen mit Ergebnissen |
| [Zeichnung (PDF)](Selection-Panel-Zeichnung-A3.pdf) | Zusammenbau und Bohrbild auf zwei A3-Blättern im Maßstab 1:1, Rasterdetail 5:1 |
| [STEP-Export](Selection-Panel.step) | Körper für andere CAD-Programme, ohne Lochraster |
| [FEM-Ergebnis](FEM/Ergebnis.json) | Kennwerte für Taster 6 und Maßzahlen der Zeichnungen |
| [Einflussfelder](FEM/Einflussfelder.json) | Durchbiegung und Schraubenkräfte je 1 N für alle zehn Taster und beide Lagerungen |
| [Lochstreifen](FEM/Lochstreifen.json) | Vergleich mit und ohne Löcher zur Bestimmung des Ersatz-E-Moduls |
| [Netzstudie](FEM/Netzstudie.json) | Dieselbe Last bei 2, 3 und 4,5 mm Netzweite |
| [Blender-Szene](Blender/Selection-Panel.blend?raw=true) · [Animationsskript](Blender/panel_animation.py) | Szene öffnen und mit der Leertaste abspielen |
| [Blender-Film (MP4)](Blender/Selection-Panel-Film.mp4?raw=true) | 13 s, 1280 × 720, 24 Bilder/s, ohne Ton |
| [Kraftsimulation (HTML)](Simulation/Selection-Panel-Simulation.html) | Eigenständige Datei mit Three.js, Geometrie und FEM-Feldern |
| [Prüfbericht](Test/Pruefbericht.json) · [Dateistand](stand.json) | Test mit 2,0 mm Plattendicke und Prüfsummen der veröffentlichten Ableitungen |
| [Quellen](Quellen/) | Python-Skripte, Dreiecksnetze und Vorlagen |

## Maße und Bezüge

| Bezug | Lage | Woran er hängt |
|-------|------------------------------|--------------------------------------------|
| A | Tisch, z = 0 | alle Höhen |
| B | vordere Längskante, y = 0 | Tasterseite |
| C | linke Kante, x = 0 | Blick auf die Bestückung, USB hinten |
| Loch (1, 1) | vorn links, 2,53 / 1,74 mm von C / B | alle Bauteile, nach Spalte und Zeile |

| Maß | Wert | Beleg |
|---------------------------|---------------|--------------------------------------------|
| Europakarte | 160 × 100 mm | Aus dem Foto ergeben sich 159 ± 1 und 99,8 ± 1 mm |
| Tisch bis Plattenoberseite | 30 mm | Vorgabe 3 cm, aus dem Video 30,2 ± 0,6 mm |
| Plattendicke | 1,6 mm | am 29.12.2026 bestätigt |
| Lochraster | 2,54 mm, 62 × 39 Löcher | im Foto ausgezählt |
| Schrauben | je zweites Loch von der Ecke, Abstand 149,86 × 91,44 mm | Foto |
| Taster zu Taster | 5 Löcher = 12,70 mm | Foto |

Mit XIAO ist das Panel insgesamt 45,4 mm hoch.

## Was noch zu messen ist

| Kürzel | So misst du | Angenommen |
|---------------|--------------------------------------------|------------:|
| `loch` | Durchmesser eines Rasterlochs | 1,0 mm |
| `taster_luft` | Platine bis Gehäuseboden der Taster | 1,5 mm |
| `elko_d`, `elko_h` | Durchmesser und Höhe der Kondensatoren | 5 und 11 mm |

Die übrigen Bauteilhöhen sind übliche Bauformen. Welche Herkunft ein Maß hat, steht in der Tabelle „Masse“ in Spalte C. Kabel und Lötstellen fehlen im Modell.

## Voraussetzungen für Änderungen

| Aufgabe | Werkzeuge |
|---|---|
| Stand prüfen und Modell bearbeiten | Python 3, FreeCAD 26.3 mit `freecadcmd` und TechDraw |
| FEM rechnen und Zeichnungen ausgeben | FreeCAD FEM mit Gmsh, CalculiX, NumPy und SciPy, dazu `qpdf` oder `pdfunite` für die beiden Blätter |
| Szene und Film neu erstellen | Blender 5.3 und FFmpeg mit `libx264` |
| HTML aus vorhandenen Daten erzeugen | Python 3 mit Standardbibliothek |

Die Standardpfade in [bauen.py](Quellen/bauen.py) sind für macOS eingerichtet.
Bei abweichender Installation zeigt `FREECAD_BIN` auf das Verzeichnis mit
`freecad` und `freecadcmd`. `BLENDER_BIN` und `FFMPEG_BIN` geben jeweils den
vollständigen Pfad zum Programm an. Eines der PDF-Werkzeuge muss über `PATH` erreichbar sein.

## Ein Maß ändern

1. Kopiere den Ordner `cad/` für eigene Versuche. Der vollständige Lauf aktualisiert das Modell und überschreibt die Ableitungen in diesem Ordner.
2. Öffne `Selection-Panel.FCStd` und doppelklicke auf die Tabelle „Masse“. Ändere in Spalte B zum Beispiel `dicke` auf `=2 mm`. Körper, Zeichnungsblätter und Stückliste folgen der Änderung.
3. Setze in „Stellung“ die Werte `aktiv` und `druck` für den Export auf null. Speichere das Modell und schließe FreeCAD.
4. Wechsle im Terminal in den Ordner `Quellen` deiner Kopie und führe diese Befehle aus.

```bash
python3 bauen.py stand     # veraltete Dateien finden
python3 bauen.py           # FEM, Zeichnung, STEP, Netze, Film und Simulation neu erzeugen
python3 bauen.py stand     # zehn Dateien und zwei FEM-Ergebnisse prüfen
```

`bauen.py` übernimmt die Maße aus der FCStd. Den Wert `e_faktor` berechnet es
aus der FEM am Lochstreifen. Die Modellkennungen und Dateiprüfsummen stehen in
[`stand.json`](stand.json). Wenn du nur die HTML-Vorlage geändert hast, genügt
`python3 bauen.py simulation`.

## Was danach neu erzeugt werden muss

Die folgende Tabelle zeigt, welche Ableitungen nach einer Änderung neu zu berechnen sind.

| Datei | Neu erzeugen mit | Wird veraltet durch |
|----------------------------------------------|-------------------|------------------------------------------|
| FEM-Ergebnis in der FCStd, `FEM/Ergebnis.json` | `bauen.py modell` | Platte, Bohrungen, Taster- und Schraubenlage, Kraft, Lasttaster, E-Modul, Netz |
| `FEM/Lochstreifen.json` | `bauen.py fem` | `raster`, `loch`, `dicke`, `e_modul` |
| `FEM/Einflussfelder.json` | `bauen.py fem` | Platte, Bohrungen, Taster- und Schraubenlage, E-Modul |
| `FEM/Netzstudie.json` | `bauen.py fem` | wie `Ergebnis.json` |
| `Selection-Panel-Zeichnung-A3.pdf` | `bauen.py modell` | jedes Geometriemaß |
| `Selection-Panel.step` | `bauen.py modell` | jedes Geometriemaß |
| `Quellen/netze.json` | `bauen.py modell` | jedes Geometriemaß, Kraft, E-Modul, Maße des Kraftpfeils |
| `Blender/Selection-Panel.blend` und `-Film.mp4` | `bauen.py film` | wie `netze.json` |
| `Simulation/Selection-Panel-Simulation.html` | `bauen.py simulation` | wie `netze.json` |

Beim vollständigen Lauf folgt auf `fem` der Schritt `modell`. Danach laufen
`film` und `simulation` parallel. Eine geänderte `hoehe` verschiebt die Platte,
die FEM-Kennwerte bleiben gleich. Dafür reicht `python3 bauen.py modell film simulation`.

## Was gerechnet ist

Für die **statische FEM** wirken 2,1 N auf Taster 6. Das entspricht dem oberen
Wert der angesetzten Betätigungskraft von 1,6 ± 0,5 N (PHAP33, S. C-13).
Die Kraft gelangt über vier Lötstellen in die Platte.

- Bei **„Füße lose“** bleiben die Schrauben am Ort und können kippen. Bei **„eingespannt“** sind auch die Drehungen gesperrt.
- Für das **Hartpapier** setzt das Modell einen Biege-E-Modul von 7000 MPa und eine angenommene Querkontraktionszahl von 0,3 an. Der [Vergleich zweier Streifen](FEM/Lochstreifen.json) mit und ohne Bohrungen ergibt den Faktor 0,7422. Der Ersatz-E-Modul von 5195,4 MPa berücksichtigt so die 2414 Rasterlöcher.
- **Gmsh** erzeugt Tetraeder zweiter Ordnung mit höchstens 3 mm Soll-Netzweite. **CalculiX** löst das Gleichungssystem.

| Ergebnis bei 2,1 N auf Taster 6 | Füße lose | eingespannt |
|----------------------------------------|---------:|---------:|
| Platine gibt am Taster nach | **1,10 mm** | 0,45 mm |
| größte Durchbiegung, an der Vorderkante | 1,23 mm | 0,53 mm |
| Vergleichsspannung ohne Lochrand | 3,0 MPa | 3,5 MPa |
| Kraft auf die Schrauben vorn links / vorn rechts | 1,00 / 0,90 N | 1,03 / 0,90 N |
| Kraft auf die Schrauben hinten links / hinten rechts | 0,11 / 0,10 N | 0,09 / 0,08 N |

Die Werte sind gerundet. In den [FEM-Ergebnissen](FEM/Ergebnis.json) summieren
sich die vier Auflagerkräfte bei beiden Lagerungen auf 2,10 N.
In der [Netzstudie](FEM/Netzstudie.json) ändert sich die Durchbiegung zwischen
2 und 4,5 mm Netzweite um weniger als 0,7 %.

**Plausibilitätsprüfung.** Für einen beidseitig aufliegenden Balken gilt unter
mittiger Einzellast `s = F·l³ / (48·E·I)`. Mit der vollen Plattenbreite ergibt das
0,83 mm, mit der halben Breite 1,66 mm. Das FEM-Ergebnis von 1,10 mm liegt dazwischen.

**Grenzen des Modells.** Die Durchbiegung am realen Panel wurde noch nicht
gemessen. Eigengewicht, Schraubenvorspannung, Kupfer, die Versteifung durch
Bauteile und Schwingungen fehlen im Modell. Der Ersatz-E-Modul beschreibt die
Biegesteifigkeit der Platte. Lokale Spannungen an einzelnen Rasterlöchern lassen
sich daraus nur abschätzen. Ein Festigkeitsnachweis steht aus.

## Film und Simulation

Im [Blender-Film](https://www.messlabor.cloud/assets/selection-panel-film.mp4) siehst du
zuerst die Taster 3, 7 und 10 und anschließend Taster 6 aus der Nähe.
Der Pfeil zeigt auf den gedrückten Taster und wächst um 12 mm pro Newton.
Die LED bleibt nach dem Loslassen an. Die Durchbiegung ist im Film maßstäblich.

In der [Kraftsimulation](https://www.messlabor.cloud/selection-panel-simulation.html)
kannst du die Platine drehen und alle zehn Taster vergleichen. Die Simulation
skaliert die vorberechneten FEM-Felder linear mit der eingestellten Kraft.
Bei 1,5 N bleibt der simulierte Kontakt offen, bei 1,6 N schließt er.
Die Meldung `PRESS 006` für Taster 6 entsteht im Browser.
„Überhöhung im Bild“ vergrößert nur die sichtbare Verformung. Die angezeigten
Millimeterwerte bleiben gleich.

## Test an einer Kopie

Der [Prüfbericht](Test/Pruefbericht.json) vergleicht das Original mit einer
Kopie, deren Plattendicke von 1,6 auf 2,0 mm steigt.

| Prüfung | Ergebnis |
|------------------------------------------|--------------------------------------------------|
| Maßzahlen auf den Blättern | nur `dicke` ändert sich, 1,6 → 2,0 mm, alle anderen bleiben gleich |
| Stand direkt nach der Änderung | alle 12 Einträge veraltet: 10 Dateien und die 2 FEM-Ergebnisse in der FCStd |
| Stand nach `bauen.py` | alle 12 Einträge aktuell |
| Durchbiegung an Taster 6, Füße lose | 1,10 → 0,57 mm, Verhältnis 0,516 |
| Durchbiegung an Taster 6, eingespannt | 0,45 → 0,24 mm, Verhältnis 0,521 |
| Erwartung aus I ~ Dicke³ und neuem Ersatz-E-Modul | Verhältnis 0,514 |
| Original | unverändert, Prüfsummen aller Dateien gleich |

Der Test ändert außerdem 16 Parameter einzeln und setzt sie wieder zurück.
Die folgende Auswahl zeigt, welche weiteren Größen sich jeweils ändern.

| Geändert | Maßzahlen, die sich mit ändern | Weitere Folgen |
|------------------------|------------------------------------------------|----------------------------------|
| `laenge` 160 → 170 mm | Länge, Schraubenabstand, Randabstände in x | 2570 statt 2414 Rasterlöcher |
| `hoehe` 30 → 40 mm | Höhe 40 und Gesamthöhe 55,4 mm | Schrauben werden M3×40 |
| `raster` 2,54 → 2,5 mm | alle Lagemaße | 2453 Rasterlöcher |
| `teilung` 5 → 6 Löcher | Teilung 15,24 mm und Lage von Taster 1 | Taster, LEDs und Widerstände wandern mit |
| `kraft` 2,1 → 3 N | keine | FEM, Film und Simulation veraltet |

Im Ordner `cad/Quellen/` führt `python3 panel_test.py einzeln` die Einzeländerungen
sowie das Speichern und Wiederöffnen aus. Der vollständige Test mit
`python3 panel_test.py` erstellt `Test/dicke-2.0mm/` neu und ersetzt den
Prüfbericht. Die Testkopie bleibt lokal.

Die Lastfälle laufen parallel. Gmsh erzeugt jedes einzelne Netz mit einem
Thread. Meldet CalculiX ein entartetes Element mit nichtpositiver
Jacobi-Determinante, erzeugt das Skript das Netz einmal mit zusätzlicher
Netgen-Optimierung neu. Schlägt auch dieser Lauf fehl, bricht die Berechnung ab.
Beim Neuvernetzen können sich Knotenanzahl und Nachkommastellen der Ergebnisse ändern.

Im Kontrolllauf mit **1,6 mm** ergab die Neuberechnung des Lochstreifens einen
Faktor von 0,7423 gegenüber 0,7422 im veröffentlichten Modell. Bei 2,1 N blieb
die Abweichung der berechneten Durchbiegung an allen zehn Tastern für beide
Lagerungen unter 0,00032 mm. Dieser Vergleich prüft die numerische
Wiederholbarkeit. Die Messung am Prototyp bleibt offen.

## Quellen

- [Fotos und Schaltung des Lochraster-Prototyps](../stromlaufplan-leiterplatine/Prototyp10/) sowie das [Video des realen Panels](../docs/images/panel-demo.mp4?raw=true).
- APEM, Datenblatt der Kurzhubtaster PHAP33, S. C-13.
- Amsler & Frey, [Datenblatt HP 2061](https://media.distrelec.com/Web/Downloads/ta/_d/iwHP2061_Data_D.pdf) (Hartpapier PF CP 201).
- P. A. Tipler und G. Mosca (2024), *Tipler Physik. Für Studierende der Naturwissenschaften und Technik.* 9. Auflage, Springer Spektrum, S. 329. DOI 10.1007/978-3-662-67936-4.

## Vorlagen und Herkunft

Der [eigene A3-Rahmen](Quellen/Vorlagen/Panel-A3.svg) adaptiert den [Rover-Rahmen von Jan Unger](https://github.com/unger-robotics/mars_rover/blob/main/cad/Quellen/Vorlagen/Rover-A3.svg) unter [MIT](../LICENSES/MIT.txt). Schriftfeld und Farben sind angepasst. Das Modell des Lochraster-Prototyps ist unabhängig von der F04-Platine und importiert deren STEP-Modelle nicht.
Die Offline-Simulation enthält Three.js r188 mit [MIT-Lizenz](Quellen/Vorlagen/three-LICENSE.txt).
Das Modell und die erste Dokumentation entstanden mit Unterstützung von
Claude Opus 5.6. Modellstand vom 29.12.2026.

Beim erneuten Speichern können FreeCAD und Blender lokale Pfade einbetten.
Prüfe vor der Veröffentlichung eigener Änderungen insbesondere die
Zeichnungsvorlagen und die Dateipfade in der Blender-Szene.
