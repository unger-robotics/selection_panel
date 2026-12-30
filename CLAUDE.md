# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projektübersicht

Selection Panel ist ein modulares Eingabesystem mit 10-100 physischen Tastern und LED-Feedback. Ein ESP32-S3 (XIAO) übernimmt die Echtzeit-I/O (200 Hz) über Schieberegister, während ein Raspberry Pi 5 die Anwendungslogik ausführt (Medienwiedergabe, Web-Dashboard).

```
Raspberry Pi 5          USB-CDC @ 115200        ESP32-S3 XIAO
(aiohttp + WebSocket) ◀───────────────────────▶ (FreeRTOS)
       │                    PRESS 001              │
       │                    LEDSET 001             │ SPI-Bus
       ▼                                           ▼
Browser Dashboard                           CD4021B (Taster)
                                            74HC595 (LEDs)
```

## Öffentliches Repository

Das Repository ist öffentlich auf GitHub (`unger-robotics/selection_panel`). Für alle committeten Dateien gilt:

- **Keine privaten Infrastruktur-Daten**: keine echten Hostnamen, IP-Adressen, SSH-Konfigurationen oder Gerätekennungen (z. B. MAC-Adressen im by-id-Pfad).
- **Beispielwerte verwenden** (Raspberry-Pi-OS-Standards): Hostname `raspberrypi` / `raspberrypi.local`, Benutzer `pi`, IP `192.168.x.x`, Gerät `/dev/serial/by-id/usb-Espressif_..._XX:XX:XX:XX:XX:XX-if00`. In Befehlen für Claude: `$PI_HOST`.
- **Gerätespezifisches gehört in Umgebungsvariablen**, nicht in den Code (z. B. `SERIAL_PORT`).
- **Keine Secrets**: keine Passwörter, Tokens, Schlüssel, E-Mail-Adressen; `.env`, `*.local.*` und `.claude/settings.local.json` nie committen.
- **Bilder und Screenshots** vor dem Hinzufügen prüfen (Browser-Leisten, Lesezeichen, Adresszeilen, Netzwerknamen).
- **Persönliche Werte** (Hostname, Pfade, Gerätepfad) stehen in `CLAUDE.local.md` (per `.gitignore` ausgeschlossen) und werden von dort gelesen, nicht in Repo-Dateien übernommen. Fehlt die Datei, nach `$PI_HOST` fragen.

## Projektstruktur

```
selection_panel/
├── firmware/           # ESP32-S3 Firmware (PlatformIO) → siehe firmware/CLAUDE.md
├── server/             # Python Backend
│   ├── server.py
│   ├── requirements.txt
│   └── media/          # Medien-Dateien (001.jpg, 001.mp3, ...)
├── dashboard/          # Web Frontend
│   ├── index.html
│   └── static/         # app.js, styles.css, favicon.ico
├── docs/
│   ├── handbuch/       # Kurzübersicht (1 Seite), Anwender- und Entwicklerdoku (Markdown → PDF)
│   ├── images/         # Foto, Demo-Video und Screenshot für die README
│   ├── md/             # Markdown-Doku zum Nachschlagen (Hauptquelle)
│   ├── latex/          # LaTeX-Quellen der PDFs → siehe docs/latex/CLAUDE.md
│   ├── konventionen/   # Leitfäden für Namen, Kommentare, Tests und Git
│   └── html/           # Pandoc-HTML aus docs/md (_site/ generiert, nicht im Repo)
├── scripts/            # Hilfsskripte
├── hardwaretest/       # Hardware-Testphasen 1-7 → siehe hardwaretest/CLAUDE.md
├── stromlaufplan-leiterplatine/  # Schaltpläne und Platinen (KiCad 10)
│   ├── Prototyp10/           # Lochraster-Prototyp Rev. 1.4 (10 Kanäle)
│   ├── Selection-Panel-F04/  # 20 Kanäle, zwei Zehnermodule + Kabel K1
│   └── Espana100-E3/         # 100 Kanäle, vierlagige Platine, Entwurf
├── CHANGELOG.md        # Keep a Changelog, SemVer
└── README.md
```

### Stromlaufpläne und Leiterplatten

- Jedes KiCad-Projekt (`Selection-Panel-F04/02-Modul/`, `Espana100-E3/`) hat eigene Symbol- und Footprint-Bibliotheken (`*.kicad_sym`, `*.pretty/`, `sym-lib-table`, `fp-lib-table`). Gleiche Footprints in beiden Projekten sind gewollt, nicht zusammenlegen.
- Einstieg und Prüfstatus stehen in der `README.md` des jeweiligen Projekts. Die CSV-Verzeichnisse und Prüfberichte sind Momentaufnahmen, kein Skript überschreibt sie. `python3 export_f04.py` (F04) prüft und exportiert in einen neuen Ordner mit Zeitstempel, `sh Test/pruefen.sh` (España 100) gibt das Prüfergebnis nur aus. Beides braucht KiCad 10 mit `kicad-cli`. `pruefen.sh` legt dabei `Espana100.kicad_prl` an (nicht ignoriert, nicht committen).
- CSV-Dateien: UTF-8, Semikolon als Trennzeichen; IDs und Kennzeichen als Text behandeln (führende Nullen, `-J11:1`).
- **Eigene Software je Platine**, `firmware/` und `server/` im Hauptordner gelten für den Prototyp mit lückenloser Registerkette:
  - `Selection-Panel-F04/Software/` ist eine abgewandelte Kopie von `firmware/`, `server/` und `dashboard/` (Basis: Commit 10c23c2). Jedes Zehnermodul hat je Richtung zwei Register mit sechs freien Bits, deshalb passt das Bit-Mapping der Haupt-Firmware nicht. Modulzahl mit `python3 module.py <1-10>` setzen (ändert Firmware und Server). Korrekturen am Hauptcode bei Bedarf dort nachziehen.
  - `Espana100-E3/Software/EspanaPWM/` ist ein eigenständiger Arduino-Sketch mit eigenen Befehlen (`STADT 17`, `REGION 1`, Antwort `OK`/`FEHLER`) und spricht nicht mit `server.py`. `Gruppen.h` wird mit `python3 Software/gruppen.py` aus `Staedte.csv` erzeugt.

## Build-Befehle

### ESP32 Firmware (PlatformIO)

```bash
cd firmware
pio run                       # Kompilieren
pio run -t upload             # Auf Gerät flashen
pio device monitor            # Serial-Monitor (115200 Baud)
pio run -t upload -t monitor  # Build + Flash + Monitor
pio run -e debug              # Debug-Build (CORE_DEBUG_LEVEL=4)
pio run -t clean              # Clean Build

# Code-Qualität
./tools/format.sh             # Code formatieren (clang-format)
./tools/lint.sh               # Statische Analyse (cppcheck)
./tools/naming.sh             # Bezeichner prüfen (clang-tidy, ohne Gerät)
```

- **Plattformversion**: `platformio.ini` ist auf `espressif32@6.13.0` festgelegt, weil `hc595.cpp` die LEDC-API von Arduino-ESP32 2.x nutzt (`ledcSetup`, `ledcAttachPin`). Mit neueren Plattformen bricht der Build dort ab (geprüft mit 9.0.0). Dieselbe API nutzen die F04-Firmware und die Hardware-Testphasen 2, 4, 5 und 6, dort gilt dieselbe Festlegung. Beim Wechsel der Version alle sechs Projekte bauen.
- **`format.sh`** erfasst `src/main.cpp` und die Header unter `src/` nicht. Das Repo enthält keine `.clang-format`, das Ergebnis hängt also von einer Datei außerhalb des Repos ab.

### Python-Server (Raspberry Pi)

```bash
cd ~/selection_panel/server
source ../venv/bin/activate
python server.py           # Server starten auf Port 8080
SERIAL_PORT=/dev/serial/by-id/usb-Espressif_... python server.py  # mit festem Port
# Dashboard: http://$PI_HOST:8080/

# Erstmaliges Setup (auf Pi)
python3 -m venv ~/selection_panel/venv
source ~/selection_panel/venv/bin/activate
pip install -r ~/selection_panel/server/requirements.txt
sudo usermod -aG dialout $USER   # Serial-Zugriff, danach neu einloggen
```

Der Server braucht nur `aiohttp`. Serial läuft ohne pyserial: unter Linux über `stty` + `os.open()`, unter macOS über `termios` am bereits geöffneten Port (`configure_macos_port()`). macOS verwirft die Einstellungen, sobald der letzte Deskriptor schließt, `stty` vor dem Öffnen wirkt dort nicht.

Auf dem Mac läuft alles ohne Pi, mit Panel am USB oder ganz ohne Gerät:

```bash
python3 -m venv venv && venv/bin/pip install -r server/requirements.txt
venv/bin/python server/server.py          # http://localhost:8080/
curl http://localhost:8080/test/play/5    # Tastendruck simulieren (Ton und Bild, keine LED)
```

Im Dashboard zuerst „Sound aktivieren“ anklicken, vorher zeigt es kein Bild. Ohne Panel sind `/health` = 503 und die Fehlermeldung alle 5 s normal. Der Port ist exklusiv zu nutzen: `pio device monitor` vorher beenden.

### Tests ohne Hardware

`firmware/` und `server/` haben keine automatischen Tests. Host-Tests gibt es nur für die Platinen-Software (in `stromlaufplan-leiterplatine/`), jedes Skript läuft einzeln:

```bash
bash Selection-Panel-F04/Software/tests/run.sh             # Firmware mit 1-10 Modulen (C++17)
node Selection-Panel-F04/Software/tests/dashboard.cjs      # Dashboard-Preload
python3 Selection-Panel-F04/Software/tests/test_server.py  # nur Linux, braucht aiohttp
sh Espana100-E3/Test/test.sh                               # Bedienlogik (C++17)
python3 Espana100-E3/Test/kanaltest.py                     # Netzliste gegen Sollzuordnung
sh Espana100-E3/Test/pruefen.sh                            # ERC, DRC, Netzliste (KiCad 10)
```

### Hilfsskripte

```bash
./scripts/generate_test_media.sh      # Erzeugt 001-010.jpg/.mp3 in server/media-test/ (ImageMagick, ffmpeg, bc); --ersetzen setzt sie mit Sicherung in ein bestehendes Ziel ein
./scripts/optimize-project-images.sh  # Bilder für Web optimieren
./scripts/rename_images.sh            # Bilder umbenennen (001.jpg, ...)
./scripts/rename_sounds.sh            # Audio umbenennen (001.mp3, ...)
./scripts/convert_mov_to_mp4.sh       # MOV → MP4 konvertieren
python3 scripts/md_to_html_converter.py  # docs/md → docs/html/_site (benötigt pandoc, nicht committen)
```

### Dokumentation (PDF)

```bash
cd docs/handbuch
make            # kurzuebersicht.pdf, anwenderdoku.pdf, entwicklerdoku.pdf (pandoc, XeLaTeX, rsvg-convert)

cd docs/latex
make            # Alle PDFs bauen (XeLaTeX + latexmk), Ausgabe in build/
make clean      # Temp-Dateien löschen
```

- `docs/handbuch/latex/` ist eine unveränderte Teilkopie von `unger-robotics/schreiben_md_pdf`. Layout dort ändern und neu übernehmen, nicht hier. PDFs nicht committen.
- Ändert sich Verhalten in Firmware, Server oder Dashboard, alle drei Fassungen nachziehen: `docs/handbuch/`, `docs/md/` und `docs/latex/content/` (dieselben Kapitel als LaTeX), dazu `firmware/docs/`.

### HTTP-Endpoints testen

```bash
PI_HOST=<pi-host>                         # Wert aus CLAUDE.local.md
curl http://$PI_HOST:8080/status | jq     # Server-Status
curl http://$PI_HOST:8080/health          # Health-Check (200/503)
curl http://$PI_HOST:8080/test/play/5     # Tastendruck simulieren (1-basiert!)
curl http://$PI_HOST:8080/test/stop       # Wiedergabe stoppen
```

### Serial-Tests (auf Pi ausführen)

```bash
# ESP32-Gerät finden (stabiler by-id Pfad)
# Bei mehreren ESP32 den Pfad des Panels einsetzen (CLAUDE.local.md), nicht den ersten Treffer
ls /dev/serial/by-id/
SERIAL_PORT=/dev/serial/by-id/usb-Espressif_..._XX:XX:XX:XX:XX:XX-if00

# Testbefehle senden
stty -F $SERIAL_PORT 115200 raw -echo
echo "PING" > $SERIAL_PORT       # Erwartet: PONG
echo "STATUS" > $SERIAL_PORT     # Aktuellen Zustand anzeigen
echo "LEDSET 001" > $SERIAL_PORT # LED 1 setzen (One-Hot)
echo "LEDCLR" > $SERIAL_PORT     # Alle LEDs aus

# Interaktiver Modus
screen $SERIAL_PORT 115200   # Beenden: Ctrl+A, K, Y
```

Läuft der systemd-Service, belegt er den Port. Vor manuellen Serial-Tests stoppen: `sudo systemctl stop selection-panel`.

### Deployment (Entwicklungsrechner → Pi)

```bash
# Mit Git (empfohlen)
git add -A && git commit -m "..." && git push
ssh $PI_HOST "cd ~/selection_panel && git pull && sudo systemctl restart selection-panel"

# Alternativ mit rsync (ohne Commit)
rsync -avz --delete \
    --exclude='firmware' --exclude='hardwaretest' --exclude='venv' \
    --exclude='.git' --exclude='__pycache__' \
    . $PI_HOST:~/selection_panel/
```

`--delete` entfernt auf dem Pi alles, was lokal fehlt, auch zusätzliche Dateien in `server/media/`. Vorher mit `-n` prüfen.

### systemd-Service

```bash
sudo systemctl restart selection-panel  # Neu starten
sudo systemctl status selection-panel   # Status
journalctl -u selection-panel -f        # Live-Logs
```

Die Unit startet den Server über `flock -n /var/lock/esp32-serial.lock`, damit andere Programme auf dem Pi nicht gleichzeitig auf den ESP32-Port zugreifen. Den Port setzt `Environment=SERIAL_PORT=...` in der Unit. Vorlage: `docs/md/PI-INTEGRATION.md`.

## Architektur

### Firmware-Schichtenmodell (Abhängigkeiten nur nach unten)

| Schicht | Verzeichnis | Verantwortung |
|---------|-------------|---------------|
| Entry | `main.cpp` | Queue-Erstellung, Task-Start |
| App | `src/app/` | FreeRTOS Tasks (io_task @ 200Hz, serial_task) |
| Logic | `src/logic/` | Entprellung (30ms), Auswahllogik |
| Driver | `src/drivers/` | CD4021B (Taster-Input), 74HC595 (LED-Output) |
| HAL | `src/hal/` | SPI-Bus-Abstraktion mit Mutex |

### Kritische Design-Entscheidungen

- **Gemeinsamer SPI-Bus**: CD4021B (MODE1, 500kHz) und 74HC595 (MODE0, 1MHz) teilen SCK. `SpiGuard` (RAII) stellt korrekten Modus-Wechsel sicher.
- **First-Bit-Problem**: CD4021B gibt Q8 sofort nach Parallel-Load aus, vor dem ersten Takt. Lösung: `digitalRead()` erfasst es vor dem SPI-Transfer in `cd4021.cpp`.
- **Queue-Entkopplung**: io_task blockiert nie; serial_task kann langsam sein. LogEvent-Queue liefert atomare Snapshots.
- **Active-Low Taster**: Pull-up-Widerstände bedeuten 0 = gedrückt. Nutze `is_button_pressed()` aus `bitops.h`.
- **LED-Refresh**: Wegen geteiltem SPI-Bus wird LED-Zustand jeden Zyklus aufgefrischt, um Glitches zu verhindern.

### FreeRTOS-Timing

- Core 0: Reserviert für WiFi/BLE Stack
- Core 1: Anwendung (IO + Serial Tasks)
- IO-Task Priorität: 5 (hoch, muss 200Hz jitterfrei halten)
- Serial-Task Priorität: 2 (darf drosseln, darf IO nicht blockieren)
- 5ms Zyklus-Budget: ~120µs genutzt (2.4%), bei 100 Tastern ~600µs (12%)

### Server-Architektur

- **aiohttp + asyncio**: Non-blocking I/O für WebSocket und Serial
- **Thread-basierter Serial-Reader**: Behandelt USB-CDC-Fragmentierung mit 50ms Timeout (`FRAGMENT_TIMEOUT_MS`), Reconnect nach 5 s. Ein gezogenes Kabel meldet `poll()` mit `POLLHUP`, `read()` liefert dann nur leere Daten und keinen Fehler
- **Preempt-Policy**: Neuer Tastendruck stoppt sofort die aktuelle Wiedergabe (`stop` + `play` parallel per `asyncio.gather`)
- **Wiedergabe-Ende**: `ended` vom Browser schaltet per `LEDCLR` ab, aber nur wenn die ID noch aktuell ist (Race-Schutz)

## Konfiguration

### Firmware (`firmware/include/config.h`)

```cpp
constexpr uint8_t BTN_COUNT = 10;           // Skalierbar auf 100
constexpr uint8_t LED_COUNT = 10;
constexpr uint32_t IO_PERIOD_MS = 5;        // 200 Hz
constexpr uint32_t DEBOUNCE_MS = 30;
constexpr bool LATCH_SELECTION = true;      // Auswahl bleibt nach Loslassen
constexpr bool SERIAL_PROTOCOL_ONLY = true; // Debug-Logs für Pi deaktivieren
```

### Server (`server/server.py`)

- `PROTOTYPE_MODE = True` für 10 Medien, `False` für 100
- `ESP32_SETS_LED_LOCALLY = True` - ESP32 setzt LED bei Tastendruck selbst
- `HTTP_PORT = 8080`
- Serial-Port über Umgebungsvariable `SERIAL_PORT` (by-id Pfad). Ohne Angabe sucht `resolve_serial_port()` bei jedem Verbindungsversuch nach `SERIAL_PORT_PATTERN` (`/dev/serial/by-id/usb-Espressif*`), sonst `SERIAL_PORT_FALLBACK` (`/dev/ttyACM0`). Unter macOS sucht sie nach `/dev/cu.usbmodem*`, die Nummer hängt von der USB-Buchse ab. Bei mehreren ESP32 nimmt sie den ersten Treffer und warnt; dann `SERIAL_PORT` setzen. `/status` liefert den genutzten Port.

### Versionen

- Projektversion (aktuell 2.6.0): `VERSION` in `server/server.py`, `CHANGELOG.md`, `README.md`
- Firmware-Versionsstring separat in `firmware/src/app/serial_task.cpp` (`FW selection-panel v2.5.1`, an zwei Stellen) - bei Versionssprung mit anpassen
- Änderungen in `CHANGELOG.md` eintragen (Keep a Changelog, deutsch)

## Protokoll-Referenz

**Wichtig:** Alle IDs sind 1-basiert und 3-stellig formatiert (001-100).

**Boot-Sequenz:** `READY` kommt nur nach einem Neustart des ESP32. Wer ihn selbst neu startet, wartet darauf (Timeout 5 Sekunden). Läuft er schon, Verbindung mit `PING` prüfen. `server.py` wartet nicht auf `READY`.

**Auswahl bleibt bestehen:** Mit `LATCH_SELECTION = true` meldet die Firmware das Loslassen nicht. Derselbe Taster sendet erst nach `LEDCLR` oder nach einem anderen Taster wieder `PRESS`. Meldet kein Browser `ended`, wirkt der Taster deshalb wie tot.

### Serial (ESP32 → Pi)
- `READY` - Boot abgeschlossen
- `FW <version>` - Firmware-Version
- `PRESS 001` - Taster gedrückt (neue Auswahl)
- `RELEASE 001` - nur mit `LATCH_SELECTION = false`
- `PONG` - Antwort auf PING
- `OK` - Befehl angenommen (LED-Queue mit 8 Plätzen, bei voller Queue verworfen)
- `ERROR <msg>` - Fehler (`INVALID_ID`, `UNKNOWN_CMD`)

### Serial (Pi → ESP32)
- `LEDSET 001` - One-Hot: nur diese LED an
- `LEDON/LEDOFF 001` - Additiv ein/aus
- `LEDCLR` / `LEDALL` - Alle aus/an
- `PING` / `STATUS` / `VERSION` / `HELP`

Andere Befehle beantwortet die Firmware mit `ERROR UNKNOWN_CMD`.

### WebSocket (Server ↔ Browser, `/ws`)
- Server → Browser: `{"type":"play","id":3}`, `{"type":"stop"}`
- Browser → Server: `{"type":"ended","id":3}`, `{"type":"ping"}` (wird ignoriert)

### HTTP
- `/` Dashboard, `/static/`, `/media/`, `/favicon.ico`
- `/status` (JSON), `/health` (200/503)
- `/test/play/{id}` (1-basiert), `/test/stop`

## Coding-Standards

| Element | Stil | Beispiel |
|---------|------|----------|
| Dateien | snake_case | `spi_bus.cpp` |
| Typen (Struct, Enum, Alias) | PascalCase | `LogEvent`, `LedCommand` |
| Funktionen | snake_case | `start_io_task` |
| Klassen | PascalCase | `SpiBus` |
| Private Member | `_` Suffix | `mtx_`, `raw_prev_` |
| Modul-lokale Variablen (`static`) | `s_` Präfix | `s_log_queue` |
| Größen mit Einheit | Einheit am Ende | `now_ms`, `SPI_HZ_BTN` |
| Konstanten | UPPER_SNAKE_CASE | `BTN_COUNT` |

`firmware/`, `server/` und `scripts/` folgen den Leitfäden in `docs/konventionen/`: Schnittstellenkommentare nennen Einheit, Bereich und Fehlerreaktion, Python-Docstrings beginnen mit einer Aufforderung (Google-Stil). Python prüft `ruff check .` (Regeln in `pyproject.toml`). Konstanten bleiben UPPER_SNAKE_CASE. `hardwaretest/` und die Platinen-Software behalten ihre alten Namen (`readRaw`, `log_event_t`), beim Übertragen von Code darauf achten. Commit-Präfixe und Scopes: `docs/md/GIT.md`.

**Regeln:**
- Hardware-Zugriff nur über HAL/Drivers-Schichten
- Keine Magic Numbers - nutze `config.h`
- Kein `Serial.print()` im IO-Task-Pfad (Queue zum serial_task nutzen)
- Kein blockierendes `delay()` in Tasks (`vTaskDelayUntil` verwenden)

## Debugging

Ausführliches Logging in `config.h` aktivieren:
```cpp
constexpr bool LOG_VERBOSE_PER_ID = true;
constexpr bool LOG_ON_RAW_CHANGE = true;
constexpr bool SERIAL_PROTOCOL_ONLY = false;
```

Achtung: Mit `SERIAL_PROTOCOL_ONLY = false` kann der Pi-Server Debug-Zeilen fehlinterpretieren. Nur ohne laufenden Server verwenden.

STATUS-Ausgabe verstehen:
```
CURLED 5             ← Aktive Auswahl (Tastendruck oder LEDSET, 1-basiert, 0 = keine)
BTNS 10              ← Anzahl Taster (BTN_COUNT)
LEDS 10              ← Anzahl LEDs (LED_COUNT)
HEAP 372756          ← Freier Heap-Speicher
MODE PROTOTYPE       ← PROTOTYPE (≤10 Taster) oder PRODUCTION
OK
```

## Skalierung auf 100 Taster

Diese Stellen gemeinsam umstellen:

1. Firmware, `config.h`:
```cpp
constexpr uint8_t BTN_COUNT = 100;
constexpr uint8_t LED_COUNT = 100;
```

`BTN_BYTES`/`LED_BYTES` berechnen sich automatisch auf 13. SPI-Transferzeit steigt von ~40µs auf ~320µs (innerhalb des 5ms-Budgets).

2. Server, `server/server.py`: `PROTOTYPE_MODE = False`. Sonst verwirft `parse_button_id()` Tastendrücke über 10 ohne Logmeldung.
3. Dashboard, `dashboard/static/app.js`: `CONFIG.numMedia = 100`. Sonst werden 011-100 nicht vorgeladen, sondern erst beim Tastendruck.
4. Medien 001-100 in `server/media/`.

Das gilt für eine lückenlose Kette aus 13 Registern je Richtung, nicht für verkettete Zehnermodule (F04, siehe oben).

## Pin-Belegung (XIAO ESP32-S3)

| Pin | GPIO | Funktion | Chip |
|-----|------|----------|------|
| D0 | GPIO1 | LED_RCK (Latch) | 74HC595 |
| D1 | GPIO2 | BTN_PS (Parallel/Shift) | CD4021B |
| D2 | GPIO3 | LED_OE (PWM) | 74HC595 |
| D8 | GPIO7 | SCK (gemeinsamer Takt) | Beide |
| D9 | GPIO8 | BTN_MISO | CD4021B |
| D10 | GPIO9 | LED_MOSI | 74HC595 |

Gilt auch für den XIAO ESP32-S3 Plus (16 statt 8 MB Flash, D0-D10 identisch). `platformio.ini` nutzt für beide `board = seeed_xiao_esp32s3`.

Reserviert: GPIO0 (Boot), GPIO43/44 (USB Serial), GPIO19/20 (USB D+/D-)
