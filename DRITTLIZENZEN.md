# Herkunft und Drittlizenzen · selection_panel

[Projektlizenz](LICENSE) · [Nutzungsrechte](docs/nutzungsrechte.md) · Stand 31.12.2026

## Modelle und Zeichnungen

Im [Modulordner](stromlaufplan-leiterplatine/Selection-Panel-F04/02-Modul/SP_3D/erzeugen.py) erzeugt FreeCAD die drei Hüllkörper `C_Murata_RDE.step`, `HAN_510_6324.step` und `MPE_094-1-007.step` aus den Padlagen, Gehäuseumrissen und den [Bauteilangaben](stromlaufplan-leiterplatine/Selection-Panel-F04/Listen/Datenblaetter.md). Die neuen Körper enthalten keine Geometrie aus den früheren STEP-Dateien. Der KiCad-Export `Zeichnungen/02-Modul-Stecker-Einbauraum-F02.step` verwendet diese Ersatzmodelle. Die vereinfachten Körper dienen der Einbaukontrolle. Die Originalmodelle in älteren Revisionen sind von der Freigabe ausgenommen.

Die Lochrasterbaugruppe `cad/Selection-Panel.FCStd` und ihr STEP-Export werden separat aus Projektquellen erzeugt. Der [A3-Rahmen](cad/Quellen/Vorlagen/Panel-A3.svg) ist eine Anpassung des [Rover-Rahmens](https://github.com/unger-robotics/mars_rover/blob/main/cad/Quellen/Vorlagen/Rover-A3.svg) von Jan Unger unter [MIT](https://github.com/unger-robotics/mars_rover/blob/main/cad/LICENSE.md). Die Kraftsimulation verwendet [Three.js r188, MIT](cad/Quellen/Vorlagen/three-LICENSE.txt). Der Hinweis bleibt im Einzel-HTML enthalten.

## Medien und Satz

[Zehn Urlaubsbilder und zehn generierte Testtöne](server/media/QUELLEN.md) haben getrennte Regeln. In `docs/images/panel-demo.mp4` verdecken neutrale Motive den Bildschirm über die gesamte Laufzeit. JPG und WebP wurden passend neu abgeleitet. `dashboard-007.jpg` und `docs/handbuch/images/dashboard-wiedergabe.jpg` verwenden neutrale Beispiele. Die Diagramme im Handbuch sind Projektgrafiken. [Satzvorlage und Kennzeichen](docs/handbuch/latex/LICENSE) sowie die Schrifttexte unter `docs/latex/fonts` und `docs/handbuch/latex/fonts` beachten.

## Gemeinsame Panel-Bilder

Bei `prototyp-v1-front.png`, `prototyp-v1-back.png`, `prototyp-v2-front.png` und `prototyp-v2-back.png` stimmen die Dateien in `selection_panel/docs/latex/images` und `embedded_projekt/doc/latex/images` byteweise überein. `prototyp-10x.png` und `web-dashboard*.png` liegen in unterschiedlichen Fassungen vor. Für die eigenen Aufnahmen des Aufbaus und der Projektoberfläche gilt CC BY 4.0, fremde UI-Elemente sind ausgenommen. Die frühere MIT-Erlaubnis bleibt wirksam.

`CD4021-timing.svg` ist ein neu gezeichnetes Prinzipschema für Parallelübernahme und Schiebetakt. Beide Projekte enthalten dasselbe gerenderte PNG und dasselbe neutrale `video-thumbnail.png`. Für diese neuen Grafiken gilt CC BY 4.0. Daraus folgen keine Nutzungsrechte an den privaten Urlaubsbildern.

## KiCad-Bibliotheken

Für übernommene Standardbibliotheken des KiCad Library Teams gelten [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) und die [KiCad-Ausnahme](LICENSES/KiCad-Ausnahme.txt) für Entwürfe. Der Einsatz in einer Schaltung überträgt die Bibliothekslizenz nicht auf die ganze Schaltung. Bei eigenständiger Weitergabe von Bibliotheksteilen die [Quelle](https://www.kicad.org/libraries/license/), Lizenz und Änderungen angeben und die Bedingungen für Bearbeitungen beachten.

Der [E3-Nachweis](stromlaufplan-leiterplatine/Espana100-E3/README.md) nennt die Bibliothek der KiCad-Autoren und die auf mindestens 0,15 mm verbreiterten Siebdrucklinien. Die 13 E3-Footprints und fünf F04-Footprints stimmen bei Padlage und Padgröße mit den gleichnamigen KiCad-10-Bibliotheksdateien überein. Bei F04 betrifft das DIP-16, LED D3.0, M3, den axialen DIN0207-Widerstand und SW_PUSH_6mm. Die extern referenzierten KiCad-3D-Bibliotheken werden separat installiert.

Die übrigen drei F04-Footprints beschreiben das projektspezifische Raster für Murata RDE, HARTING 09 18 510 6324 und MPE 094-1-007. Die lokalen Symbole sind für die Darstellung angepasst. Der [F04-Nachweis](stromlaufplan-leiterplatine/Selection-Panel-F04/README.md) nennt den Ausgangsstand F03, die deutschen KiCad-Zeichnungsrahmen und die angepassten Bibliotheken. Für die isolierte Weitergabe einzelner Altsymbole ohne belegte Originalvorlage wird keine zusätzliche Erlaubnis erteilt.

## KI-Mitwirkung

Im Projektverlauf nennt der Commit [`d5514f8`](https://github.com/unger-robotics/selection_panel/commit/d5514f8) Claude in seiner Mitwirkungszeile. Dieser Nachweis gilt für den betreffenden Beitrag. Am 31.12.2026 unterstützte OpenAI Codex die Arbeiten im Bereich Hüllkörper, Rahmen, Medienbereinigung und Lizenztexte. Die Zuordnung fremder Inhalte richtet sich weiterhin nach ihrer Quelle.
