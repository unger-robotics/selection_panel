# Changelog

Alle relevanten Aenderungen am Projekt werden in dieser Datei dokumentiert.

Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.0.0/).
Versionierung folgt [Semantic Versioning](https://semver.org/lang/de/).

---



## Versionsschema

```
MAJOR.MINOR.PATCH

MAJOR - Inkompatible API-Aenderungen
MINOR - Neue Features (rueckwaertskompatibel)
PATCH - Bugfixes (rueckwaertskompatibel)
```

## Aenderungstypen

- **Hinzugefuegt** - Neue Features
- **Geaendert** - Aenderungen an bestehenden Features
- **Veraltet** - Features die bald entfernt werden
- **Entfernt** - Entfernte Features
- **Behoben** - Bugfixes
- **Sicherheit** - Sicherheitsrelevante Aenderungen

---

## [Unreleased]

### Hinzugefügt

- [Mechanik des Zehn-Taster-Prototyps](cad/README.md) mit parametrischem FreeCAD-Modell, STEP-Export, zwei A3-Zeichnungsblättern und FEM für zwei Lagerungen.
- Interaktive [Kraftsimulation](cad/Simulation/Selection-Panel-Simulation.html) für alle zehn Taster und [Blender-Film mit bearbeitbarer Szene](cad/Blender/). Skripte und Prüfbericht liegen unter `cad/`.

### Geändert

- Die MIT-Lizenz nennt Jan Unger als Urheber. Die Hardwaredokumentation verweist auf das Seeed Studio Wiki. Das separate Bild des XIAO ESP32-S3 entfällt.
- Zehn selbst erzeugte Töne ersetzen die Pixabay-Musik. Da die Bereinigung die Pixabay-Dateien auch aus dem Git-Verlauf entfernt, enthält der bereinigte Tag `v2.6.0` keine MP3-Dateien. Über `MEDIA_DIR` kann der Server Bilder und Töne aus einem eigenen Ordner laden.

## [2.6.0] - 2026-12-29

### Hinzugefügt

- **Handbücher** in `docs/handbuch/`: Kurzübersicht auf einer DIN-A4-Seite (was das Projekt macht, wie es startet), Anwenderdoku (anschließen, bedienen, Medien austauschen, Störungen beheben) und Entwicklerdoku (Aufbau, Protokoll, Server, Dashboard, Tests, Betrieb). `make` baut daraus PDFs mit den Werkzeugen aus `schreiben_md_pdf`.

- **Bilder und Demo-Video** in `docs/images/`: Foto des Prototyps, Video mit Panel und Dashboard (24 s, ohne Ton), kurze Animation daraus (WebP, 6 s) und Dashboard-Screenshot, eingebunden in der README.

- **XIAO ESP32-S3 Plus** als zweites passendes Modul dokumentiert (16 MB Flash, gleiche Pins D0-D10). Firmware und Verdrahtung unverändert.

- **Server unter macOS**: `server.py` findet das Panel unter `/dev/cu.usbmodem*` und stellt den Port selbst ein. Taster, LEDs und Dashboard lassen sich damit ohne Raspberry Pi nutzen.

- Leitfäden für Namen, Kommentare, lokale Tests und Git in `docs/konventionen/`.

- España 100 E3 – [Fertigungsarchiv und Prüfprotokoll](stromlaufplan-leiterplatine/Espana100-E3/06-Fertigung/README.md) für fünf unbestückte Platinen zur Selbstbestückung. Kostenlose technische Vorprüfung am 25.12.2026 angefragt. Keine Fertigungsfreigabe.

- **Stromlaufpläne und Leiterplatten** in `stromlaufplan-leiterplatine/`:
  - `Prototyp10/`: Lochraster-Prototyp Rev. 1.4 mit Funktionsschaltplan, Schaltplan-PDF und Fotos mit Pin-1- und Sockelbelegung
  - `Selection-Panel-F04/`: 20 Kanäle aus zwei Zehnermodulen (M1, M2) mit Kabel K1; KiCad-10-Projekt, Stromlauf- und Verbindungsplan, Maßblatt, Stücklisten mit Reichelt-Import, Gerber-Archiv, Prüfberichte und Exportskript `export_f04.py`. LED-Vorwiderstände R1–R10 jetzt 330 Ω statt 3 kΩ.
  - `Espana100-E3/`: vierlagige Platine für 100 Kanäle (Kontroll-LED und Stadt-LED je Kanal) mit KiCad-10-Projekt, Stromlaufplan, Layout, Maßzeichnungen, Verzeichnissen, Prüfprotokollen und Fertigungsdaten. Entwurf ohne Fertigungsfreigabe.

### Geändert

- README: Hinweis, dass Firmware und Server zusammengehören und nicht zum gleichnamigen 10-Kanal-Panel in `embedded_projekt` (binäres Protokoll) passen; Skalierung auf 100 Taster als Liste der vier Stellen Firmware, Server, Dashboard (`CONFIG.numMedia`) und Medien
- **Server**: Serial-Port kommt aus der Umgebungsvariable `SERIAL_PORT` statt aus dem Code. Ohne Angabe sucht der Server bei jedem Verbindungsversuch nach `/dev/serial/by-id/usb-Espressif*` (Fallback `/dev/ttyACM0`) und warnt bei mehreren Treffern. `/status` zeigt den genutzten Port. Fehlt das Gerät, steht „Serial-Port nicht gefunden“ im Log statt eines stty-Fehlers.
- **Konventionen**: Bezeichner und Schnittstellenkommentare in `firmware/`, Docstrings in `server/` und `scripts/` folgen `docs/konventionen/`. Das Verhalten ist unverändert, der Maschinencode bitgleich. Neu sind `firmware/tools/naming.sh`, `firmware/.clang-tidy` und `pyproject.toml` für die Prüfung.
- **Projektstruktur**: `doc/` heißt jetzt `docs/`. Verweise, `.gitignore`, HTML-Konverter und LaTeX-Anleitung sind angepasst. Ältere Einträge nennen noch den alten Pfad.
- **Dokumentation**: README, CLAUDE.md, `docs/md/`, `docs/latex/` und `firmware/docs/` überarbeitet und mit Firmware und Server abgeglichen. systemd-Vorlage in PI-INTEGRATION mit `Environment=SERIAL_PORT=…`.

### Behoben

- **Server** (auch in der F04-Software): Nach gezogenem USB-Kabel verbindet sich der Server neu. Bisher blieb er scheinbar verbunden, lastete einen Prozessorkern aus und reagierte auf keinen Taster mehr, bis ein LED-Befehl fehlschlug (etwa am Ende eines Tons) oder er neu gestartet wurde. Lief er als eigene Sitzung, beendete ihn das System beim Abziehen sogar ganz (`SIGHUP`).
- **LaTeX-PDFs**: `make` in `docs/latex/` läuft auch auf dem Mac durch. Bisher brachen sechs von sieben Dokumenten ab, weil XeTeX dort TeX Gyre Heros und Cursor nicht über den Namen findet. Die Schriften liegen jetzt in `docs/latex/fonts/` (aus `schreiben_md_pdf`) und werden per Datei geladen. Überschriften stehen dadurch in DejaVu Sans, Code in JetBrains Mono.
- **Firmware-Build**: Plattform für `firmware/`, die F04-Firmware und die Hardware-Testphasen 2, 4, 5 und 6 auf `espressif32@6.13.0` festgelegt. Ohne feste Version nahm PlatformIO eine neuere Plattform mit Arduino-ESP32 ab 3.x, in der `ledcSetup` und `ledcAttachPin` fehlen.
- **README**: Der Server verwirft Taster-IDs über `NUM_MEDIA` ohne Warnung im Log, die beschriebene Meldung erscheint nicht.
- **Testmedien-Generator**: `scripts/generate_test_media.sh` löschte ohne Zielangabe alle `*.jpg` und `*.mp3` in `server/media/` vor der ersten Konvertierung; schlug diese fehl, waren die eingecheckten Medien verloren. Jetzt entstehen alle Dateien in einem Zwischenordner und werden geprüft (Bild lesbar, Audio mit Laufzeit), bevor sie übernommen werden. Standardziel ist `server/media-test/`; ein nicht leeres Ziel wird nur mit `--ersetzen` angefasst, und die bisherigen Medien wandern dann nach `<Ziel>.vorher-<Zeitstempel>/`. Schrift für ImageMagick 7 wird ausdrücklich gesetzt (`TESTMEDIEN_FONT`, sonst Systemschrift); ohne sie scheiterte die Bilderzeugung mit Homebrew-ImageMagick.
- **Dokumentation**, Angaben, die nicht zum Code passten:
  - `RELEASE` sendet die Firmware nur mit `LATCH_SELECTION = false`. Derselbe Taster löst erst nach `LEDCLR` oder einem anderen Taster wieder aus.
  - Taster-Bit ist `7 - ((id - 1) % 8)`, Taster 1 liegt an PI-8 und kommt zuerst. Beim CD4021B geht Q8 des hinteren Chips an DS des vorderen.
  - Fehlertexte heißen `ERROR INVALID_ID` und `ERROR UNKNOWN_CMD`.
  - `READY` kommt nur nach einem Neustart des ESP32. Das Python-Beispiel im README wartete sonst endlos.
  - Die LED leuchtet nach der Entprellung (30 ms), nicht nach unter 1 ms.
  - Pfade, erwartete Ausgaben und Versionsnummern in QUICKSTART, RUNBOOK, COMMANDS und PI-INTEGRATION; tote Links in `docs/konventionen/`.
- **Dokumentation**: Nicht existierende Serial-Befehle (`TEST`, `STOP`, `QRESET`, `HELLO`) entfernt. STATUS-Ausgabe (`CURLED`, `BTNS`, `LEDS`, `HEAP`, `MODE`, `OK`), HELP-Ausgabe und Firmware-Versionsstring (`FW selection-panel v2.5.1`) an die Firmware angepasst. Bit-Mapping-Beispiel korrigiert (Taster 1 = IC0 Bit 7).

### Entfernt

- Defekter Build-Stub `doc/latex/main/out/praesentation.pdf` aus der Versionsverwaltung. `doc/latex/build/` und `doc/latex/main/out/` werden ignoriert.

### Sicherheit

- Private Angaben aus Doku und Bildern entfernt: Hostname, IP-Adresse und MAC-Adressen durch Beispielwerte ersetzt. In den Screenshots Browser-Leisten und Lesezeichen abgeschnitten oder verpixelt.
- `.gitignore` um `CLAUDE.local.md`, `.claude/settings.local.json` und `.env` ergänzt.

## [2.5.3] - 2026-01-31

### Geaendert

- **Projektstruktur**: Reorganisiert fuer bessere Trennung
  - `server/` - Python Backend + Medien
  - `dashboard/` - Web Frontend (index.html + static/)
  - `firmware/` - ESP32 Firmware (unveraendert)
- Server-Pfade angepasst fuer neue Struktur
- Dokumentation aktualisiert (CLAUDE.md, README.md)
