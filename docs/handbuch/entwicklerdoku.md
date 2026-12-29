---
titel: "Selection Panel: Entwicklerdoku"
untertitel: "Firmware, Protokoll, Server und Dashboard ändern, testen, ausliefern"
tags:
  - selection-panel
  - esp32-s3
  - freertos
  - aiohttp
---

# System im Überblick

**KI:** Claude Opus 5.6 · **Version:** 2026-12-29

Der ESP32-S3 liest die Taster und schaltet die LEDs. Der Raspberry Pi entscheidet, was ein Tastendruck auslöst, und der Browser gibt Bild und Ton aus:

![Komponenten und Schnittstellen](images/systemueberblick.svg){width=85%}

Firmware und Server gehören zusammen: Beide sprechen das Textprotokoll aus Abschnitt „Serial-Protokoll“ und werden gemeinsam aktualisiert. IDs sind überall 1-basiert, im Protokoll und in Dateinamen dreistellig (`001` bis `100`).

Ordner im Repository:

| Ordner                          | Inhalt                                                       |
|:--------------------------------|:-------------------------------------------------------------|
| `firmware/`                     | ESP32-S3-Firmware (PlatformIO, FreeRTOS)                     |
| `server/`                       | `server.py` (aiohttp) und `media/` mit Bildern und Tönen     |
| `dashboard/`                    | `index.html`, `static/app.js`, `static/styles.css`           |
| `docs/`                         | Dokumentation                                                |
| `scripts/`                      | Testmedien erzeugen, Bilder und Töne umbenennen              |
| `hardwaretest/`                 | eigenständige Testprogramme, Phasen 1 bis 7                  |
| `stromlaufplan-leiterplatine/`  | KiCad-Projekte, teils mit eigener Software                   |

# Entwicklungsumgebung

## Firmware

PlatformIO baut und flasht die Firmware:

```bash
cd firmware
pio run                        # übersetzen
pio run -t upload -t monitor   # flashen und Ausgabe mitlesen
```

Nach dem Start meldet sich das Panel mit `READY` und `FW selection-panel v2.5.1`.

Das Panel läuft mit dem XIAO ESP32-S3 und dem XIAO ESP32-S3 Plus. Beide nutzen dieselbe Umgebung und dieselben Pins; der Plus hat 16 MB statt 8 MB Flash.

> [!warning] Plattformversion nicht anheben
>
> `platformio.ini` legt `espressif32@6.13.0` fest. `hc595.cpp` nutzt die LEDC-Funktionen von Arduino-ESP32 2.x (`ledcSetup`, `ledcAttachPin`), mit neueren Plattformen bricht der Build ab.

## Server und Dashboard

Der Server läuft auf Linux und macOS und braucht nur `aiohttp`. Im Hauptordner:

```bash
python3 -m venv venv
venv/bin/pip install -r server/requirements.txt
venv/bin/python server/server.py            # http://localhost:8080/
curl http://localhost:8080/test/play/5      # Tastendruck simulieren
```

Ohne Panel meldet der Server alle \qty{5}{\second} „Serial-Port nicht gefunden“ und `/health` liefert 503. Bild und Ton lassen sich trotzdem testen.

# Vom Tastendruck zum Bild

Ein Tastendruck durchläuft diese Schritte:

![Ablauf für Taster 3](images/tastendruck.svg){width=92%}

- **LED ohne Umweg:** Der ESP32 schaltet die LED selbst (`ESP32_SETS_LED_LOCALLY = True`). Der Server sendet beim Tastendruck keinen Befehl.
- **Neuer Taster gewinnt:** Der Server schickt `stop` und `play` sofort, auch wenn noch ein Ton läuft.
- **Schutz vor Überholern:** `ended` löscht die LED nur, wenn die gemeldete ID noch die aktuelle ist. Ein alter Ton schaltet so nicht die LED des neuen Tasters aus.
- **Ohne Browser keine Freigabe:** Meldet kein Browser `ended`, bleibt die LED an. Das passiert auch, wenn „Sound aktivieren“ fehlt.

LED und `PRESS` folgen etwa \qtyrange{30}{35}{\milli\second} nach dem letzten Prellen: `DEBOUNCE_MS` plus höchstens ein Zyklus `IO_PERIOD_MS` (errechnet, nicht gemessen).

# Firmware

## Schichten

Abhängigkeiten zeigen nur nach unten. `logic/` kennt keine Hardware und lässt sich deshalb auf dem PC übersetzen und testen:

| Schicht | Ort            | Aufgabe                                             |
|:--------|:---------------|:----------------------------------------------------|
| Entry   | `main.cpp`     | Queue anlegen, Tasks starten                        |
| App     | `src/app/`     | `io_task`, `serial_task`                            |
| Logic   | `src/logic/`   | Entprellung, Auswahl                                |
| Driver  | `src/drivers/` | CD4021B lesen, 74HC595 schreiben                    |
| HAL     | `src/hal/`     | SPI-Bus mit Mutex                                   |

Beide Tasks laufen auf Kern 1, Kern 0 bleibt für WLAN und Bluetooth frei:

| Task     | Priorität | Takt                                  | Aufgabe                                                      |
|:---------|----------:|:--------------------------------------|:-------------------------------------------------------------|
| `IO`     | 5         | fest, \qty{5}{\milli\second}          | LED-Befehle, Taster lesen, entprellen, Auswahl, LEDs schreiben |
| `Serial` | 2         | wartet auf Queue, höchstens \qty{10}{\milli\second} | Befehle lesen, `PRESS` und Antworten senden    |

Zwei Queues entkoppeln die Tasks: 32 Plätze für Ereignisse, 8 für LED-Befehle. Beide Seiten senden ohne Warten; ist eine Queue voll, geht der Eintrag verloren. Im IO-Task sind deshalb `Serial.print()` und `delay()` tabu.

## Schieberegister

Beide Ketten teilen sich den Takt, brauchen aber verschiedene SPI-Modi. `SpiGuard` sperrt den Bus und stellt den Modus um:

| Baustein | Richtung | SPI-Modus | Takt                      | Zuordnung in `bitops.h`                 |
|:---------|:---------|:----------|:--------------------------|:----------------------------------------|
| CD4021B  | Taster   | MODE1     | \qty{500}{\kilo\hertz}    | Taster 1 = Bit 7, Taster 8 = Bit 0      |
| 74HC595  | LEDs     | MODE0     | \qty{1}{\mega\hertz}      | LED 1 = Bit 0, LED 8 = Bit 7            |

- **Gegenläufige Bits:** `btn_bit(id)` ist `7 - ((id - 1) % 8)`, `led_bit(id)` ist `(id - 1) % 8`. Immer die Funktionen aus `bitops.h` verwenden.
- **Gedrückt ist 0:** Die Taster ziehen gegen Masse. `is_button_pressed()` übernimmt die Umkehr.
- **Erstes Bit:** Der CD4021B legt Taster 1 schon vor dem ersten Takt an Q8. `cd4021.cpp` liest ihn mit `digitalRead()` und schiebt die SPI-Daten um eine Stelle.
- **LEDs in jedem Zyklus schreiben:** Beim Lesen der Taster wandern Nullen durch die 74HC595. `LED_REFRESH_EVERY_CYCLE` stellt den Zustand spätestens nach einem Zyklus wieder her.

## Auswahl

Mit `LATCH_SELECTION = true` bleibt die Auswahl nach dem Loslassen bestehen:

![Zustände der Auswahl im Auslieferungszustand](images/auswahl.svg){.hoch}

Daraus folgt für alles, was am Protokoll hängt:

- `RELEASE` sendet die Firmware nur mit `LATCH_SELECTION = false`.
- Derselbe Taster meldet sich erst nach `LEDCLR` oder nach einem anderen Taster wieder.
- Werden zwei Taster im selben Zyklus erkannt, gewinnt die höhere ID.

## Einstellungen

Pins, Zeiten und Größen stehen nur in `firmware/include/config.h`:

| Konstante              | Wert    | Bedeutung                                               |
|:-----------------------|:--------|:--------------------------------------------------------|
| `BTN_COUNT`, `LED_COUNT` | `10`  | Anzahl der Kanäle, 1 bis 100                            |
| `IO_PERIOD_MS`         | `5`     | Zyklus des IO-Tasks in Millisekunden                    |
| `DEBOUNCE_MS`          | `30`    | so lange muss ein Taster stabil sein                    |
| `LATCH_SELECTION`      | `true`  | Auswahl bleibt nach dem Loslassen                       |
| `PWM_DUTY_PERCENT`     | `50`    | LED-Helligkeit in Prozent                               |
| `SERIAL_PROTOCOL_ONLY` | `true`  | nur Protokollzeilen, keine Debug-Ausgabe                |

> [!warning] Debug-Ausgabe nur ohne Server
>
> Der Server liest eine Zeile, die nur aus einer Zahl besteht, als Tastendruck. Mit `SERIAL_PROTOCOL_ONLY = false` kann er deshalb falsche Tastendrücke erkennen.

# Serial-Protokoll

Jede Nachricht ist eine ASCII-Zeile mit `\n` am Ende. Vom Panel kommen:

| Nachricht      | Bedeutung                                                      |
|:---------------|:---------------------------------------------------------------|
| `READY`        | Start abgeschlossen, einmal nach jedem Neustart des ESP32      |
| `FW …`         | Firmware-Version, nach `READY` und auf `VERSION`               |
| `PRESS 001`    | neue Auswahl                                                   |
| `RELEASE 001`  | Auswahl beendet, nur mit `LATCH_SELECTION = false`             |
| `PONG`         | Antwort auf `PING`                                             |
| `OK`           | Befehl angenommen                                              |
| `ERROR …`      | `INVALID_ID` oder `UNKNOWN_CMD`                                |

An das Panel gehen:

| Befehl                    | Wirkung                                                     |
|:--------------------------|:------------------------------------------------------------|
| `LEDSET 001`              | nur diese LED an, Auswahl wird 1                            |
| `LEDON 001`, `LEDOFF 001` | eine LED dazu- oder wegschalten                             |
| `LEDCLR`                  | alle LEDs aus, Auswahl gelöscht                             |
| `LEDALL`                  | alle LEDs an                                                |
| `PING`                    | Verbindung prüfen                                           |
| `STATUS`                  | Auswahl (`CURLED`), Kanäle, freier Speicher, Modus, dann `OK` |
| `VERSION`, `HELP`         | Firmware-Version, Befehlsliste                              |

- Befehle müssen großgeschrieben sein und in 63 Zeichen passen.
- Gültig sind die IDs 1 bis `LED_COUNT`. Bei 10 LEDs beantwortet die Firmware `LEDSET 011` mit `ERROR INVALID_ID`.
- Auf `READY` nur nach einem Neustart warten. Läuft der ESP32 schon, kommt die Zeile nicht; dann mit `PING` prüfen.
- USB-CDC kann Zeilen zerlegen. Die Firmware sendet jede Zeile mit `flush()`, der Server setzt Bruchstücke nach \qty{50}{\milli\second} zusammen.

# Server

## Verbindung zum Panel

Ein Thread liest den Port, die Ereignisse gehen an die asyncio-Schleife. Den Port bestimmt der Server bei jedem Verbindungsversuch neu:

1. Umgebungsvariable `SERIAL_PORT`
2. Linux: erster Treffer für `/dev/serial/by-id/usb-Espressif*`, sonst `/dev/ttyACM0`
3. macOS: erster Treffer für `/dev/cu.usbmodem*`

> [!warning] Mehrere ESP32 am selben Rechner
>
> Ohne `SERIAL_PORT` nimmt der Server den ersten Treffer. Hängt ein zweites Gerät am Raspberry Pi, etwa ein Roboter, öffnet er womöglich dessen Port. Dann immer den vollen `by-id`-Pfad setzen.

Ein gezogenes Kabel meldet `poll()` mit `POLLHUP`. Der Server schließt den Port und versucht es nach \qty{5}{\second} erneut. `O_NOCTTY` beim Öffnen verhindert, dass das System ihn beim Abziehen beendet.

## Schnittstellen zum Browser

Über den WebSocket `/ws` laufen drei Nachrichten: `{"type":"play","id":3}` und `{"type":"stop"}` zum Browser, `{"type":"ended","id":3}` zurück. Dazu kommen die HTTP-Adressen:

| Adresse              | Antwort                                                             |
|:---------------------|:--------------------------------------------------------------------|
| `/`                  | Dashboard                                                           |
| `/status`            | Zustand als JSON: Version, Port, Verbindung, fehlende Medien        |
| `/health`            | 200, wenn Panel verbunden und Medien vollständig, sonst 503         |
| `/test/play/{id}`    | Tastendruck simulieren, 400 bei ungültiger ID                       |
| `/test/stop`         | Wiedergabe stoppen, `LEDCLR` senden                                 |

`/test/play` schaltet keine LED ein, denn das macht sonst der ESP32. Alle Adressen sind ohne Anmeldung im ganzen Netz erreichbar.

Feste Einstellungen stehen am Anfang von `server/server.py`. `PROTOTYPE_MODE` legt fest, ob der Server 10 oder 100 Medien erwartet. Er prüft den Bestand nur beim Start.

# Dashboard

`dashboard/static/app.js` kommt ohne Framework und Build aus. Drei Punkte bestimmen den Aufbau:

- **Freigabe:** Browser spielen Ton erst nach einem Klick ab. Vorher verwirft `handlePlay()` jede Nachricht.
- **Vorladen:** Nach dem Klick lädt die Seite alle Bilder und Töne in `mediaCache`, höchstens drei Paare gleichzeitig. `CONFIG.numMedia` legt fest, wie viele.
- **Neu verbinden:** Reißt der WebSocket ab, versucht es die Seite alle \qty{5}{\second} erneut.

Der Knopf „Debug“ unten rechts (oder `Ctrl+D`) zeigt alle gesendeten und empfangenen Nachrichten. Nach einer Änderung an `app.js` oder `styles.css` in `index.html` den Zusatz `?v=…` erhöhen, sonst verwenden Browser womöglich die alte Datei.

# Testen

`firmware/` und `server/` haben keine automatischen Tests. Vor dem Zusammenführen prüfen:

| Was                 | Wie                                                              |
|:--------------------|:-----------------------------------------------------------------|
| Python-Stil         | `ruff check .`                                                   |
| Firmware übersetzt  | `pio run` in `firmware/`                                         |
| Firmware-Stil       | `./tools/lint.sh`, `./tools/naming.sh` in `firmware/`            |
| Wiedergabe          | `/test/play/3`, währenddessen `/test/play/5`, dann `/test/stop`  |
| Panel               | jeden Taster drücken, Bild, Ton und LED vergleichen              |
| Tonende             | Ton auslaufen lassen, LED geht aus, Taster meldet sich wieder    |
| Wiederverbinden     | USB-Kabel ziehen, einstecken, Taster drücken                     |

Für das direkte Gespräch mit dem Panel zuerst den Server beenden, denn der Port verträgt nur ein Programm:

```bash
sudo systemctl stop selection-panel
screen "$SERIAL_PORT" 115200   # PING eingeben; beenden mit Ctrl+A, K, Y
```

Die Software der Platine F04 bringt eigene Tests mit, die ohne Gerät laufen:

```bash
cd stromlaufplan-leiterplatine/Selection-Panel-F04/Software/tests
bash run.sh              # Firmware mit 1 bis 10 Modulen
node dashboard.cjs       # Vorladen im Dashboard
python3 test_server.py   # nur Linux, braucht aiohttp
```

# Auf 100 Taster erweitern

Vier Stellen gehören zusammen:

| Stelle                       | Änderung                                             | sonst                                            |
|:-----------------------------|:-----------------------------------------------------|:-------------------------------------------------|
| `firmware/include/config.h`  | `BTN_COUNT` und `LED_COUNT` auf `100`, neu flashen   | Taster ab 11 werden nicht gelesen                |
| `server/server.py`           | `PROTOTYPE_MODE = False`                             | Server verwirft `PRESS 011` ohne Meldung im Log  |
| `dashboard/static/app.js`    | `CONFIG.numMedia = 100`                              | Medien ab 011 laden erst beim Tastendruck        |
| `server/media/`              | `001` bis `100`, je `.jpg` und `.mp3`                | `/health` meldet 503                             |

Das gilt für eine lückenlose Kette aus 13 Registern je Richtung. Die Platine F04 lässt in jedem Zehnermodul sechs Bits frei und hat deshalb eine eigene Software in `Selection-Panel-F04/Software/`. España 100 E3 nutzt einen eigenen Sketch mit eigenem Protokoll.

# Betrieb auf dem Raspberry Pi

Ein systemd-Dienst startet den Server. Die Vorlage steht in `docs/md/PI-INTEGRATION.md`. Zwei Zeilen sind gerätespezifisch oder leicht zu übersehen:

- `Environment=SERIAL_PORT=…` enthält den `by-id`-Pfad des Panels. Nach dem Tausch des ESP32 hier den neuen Pfad eintragen, dann `sudo systemctl daemon-reload`.
- `flock -n /var/lock/esp32-serial.lock` hält andere Programme vom Port fern, die dieselbe Sperre benutzen. Ist sie belegt, versucht es der Dienst alle \qty{5}{\second} erneut.

Neuen Stand ausliefern:

```bash
ssh pi@raspberrypi.local
cd ~/selection_panel
git status --short        # zeigt lokal ausgetauschte Medien
git pull --ff-only
sudo systemctl restart selection-panel
curl http://localhost:8080/health
```

> [!warning] Eigene Medien und Git
>
> Die Testmedien 001 bis 010 sind versioniert. Ändert ein neuer Stand eine ausgetauschte Datei, bricht `git pull` ab.

Meldungen des Dienstes:

| Meldung im Log                               | Bedeutung                                                    |
|:---------------------------------------------|:-------------------------------------------------------------|
| `Serial verbunden: …`                        | Port offen, Panel erreichbar                                 |
| `Serial-Port nicht gefunden: …`              | Kabel, Ladekabel ohne Daten oder falsche Kennung             |
| `Serial-Lesefehler: Verbindung getrennt`     | Kabel gezogen, nächster Versuch nach \qty{5}{\second}        |
| `Keine Berechtigung fuer …`                  | Benutzer fehlt in der Gruppe `dialout`                       |
| `Mehrere ESP32 gefunden, …`                  | `SERIAL_PORT` setzen                                         |
| `Fehlende Medien: …`                         | Datei fehlt oder ist leer                                    |

# Änderungen einbringen

1. Branch von `main` anlegen.
2. Ändern und nach Abschnitt „Testen“ prüfen.
3. `CHANGELOG.md` unter `[Unreleased]` ergänzen.
4. Commit mit Präfix und Bereich, etwa `fix(server): …` oder `docs: …`, dann Pull Request.

Namen und Kommentare folgen `docs/konventionen/`. Das Repository ist öffentlich: keine echten Hostnamen, IP-Adressen oder Gerätekennungen, keine Zugangsdaten.

Bei einer neuen Version ändern sich diese Stellen:

| Version    | Datei                                                                             |
|:-----------|:----------------------------------------------------------------------------------|
| Projekt    | `server/server.py` (`VERSION`), `README.md`, `CHANGELOG.md`, Fußzeile in `dashboard/index.html` |
| Firmware   | `firmware/src/app/serial_task.cpp`, zweimal `FW selection-panel …`                |
| Dashboard  | `dashboard/static/app.js`, `?v=…` in `dashboard/index.html`                       |

# Weitere Dokumente

| Frage                                     | Dokument                                             |
|:------------------------------------------|:-----------------------------------------------------|
| Schaltung, Pins, Vorwiderstände           | `firmware/docs/HARDWARE.md`                          |
| Klassen und Zeiten der Firmware           | `firmware/docs/DEVELOPER.md`                         |
| Entprellung und Auswahl im Detail         | `firmware/docs/ALGORITHM.md`                         |
| Protokoll mit Beispielsitzung             | `docs/md/PROTOCOL.md`                                |
| Dienst einrichten, Port mit anderen teilen | `docs/md/PI-INTEGRATION.md`, `docs/md/USB-PORT-VERWALTUNG.md` |
| Fehlersuche an Hardware und Server        | `docs/md/RUNBOOK.md`                                 |
| Platinen und Prüfstände                   | `stromlaufplan-leiterplatine/`, README je Ordner     |
