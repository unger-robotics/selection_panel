# Selection Panel: Protokoll-Referenz

Version 2.6.0 | Serial + WebSocket API | Stand: 2026-12-29

## Übersicht

Das Selection Panel verwendet zwei Protokolle:

1. **Serial-Protokoll** (ESP32 ↔ Pi): Zeilenbasiert, ASCII, LF-terminiert
2. **WebSocket-Protokoll** (Server ↔ Browser): JSON-basiert

```
┌─────────────┐                          ┌─────────────┐                          ┌─────────────┐
│             │   PRESS 001              │             │ {"type":"play","id":1}   │             │
│   ESP32-S3  │ ──────────────────────▶  │  server.py  │ ──────────────────────▶  │   Browser   │
│             │                          │             │                          │             │
│             │   LEDCLR                 │             │ {"type":"ended","id":1}  │             │
│             │ ◀──────────────────────  │             │ ◀──────────────────────  │             │
└─────────────┘                          └─────────────┘                          └─────────────┘
     Serial                                                    WebSocket
 USB-CDC @ 115200                                           ws://host:8080/ws
```

## Verbindungsaufbau

### Serial (ESP32 ↔ Pi)

Nach dem Start sendet der ESP32 automatisch:

```
READY
FW selection-panel v2.5.1
```

`READY` kommt genau einmal nach jedem Neustart des ESP32. Wer den ESP32 selbst neu startet, wartet mit Befehlen bis zu dieser Zeile (Timeout 5 Sekunden). Läuft der ESP32 schon, kommt `READY` nicht mehr; dann die Verbindung mit `PING` prüfen. `server.py` wartet nicht auf `READY`, sondern gilt als verbunden, sobald der Port offen ist.

### WebSocket (Server ↔ Browser)

Der Browser verbindet sich zu `ws://host:8080/ws`. Nach Verbindung ist der Client sofort empfangsbereit.

---

# Teil 1: Serial-Protokoll (ESP32 ↔ Pi)

IDs sind 1-basiert und 3-stellig formatiert (001-100). Physikalisch: USB-CDC @ 115200 Baud, 8N1.

## Nachrichten ESP32 → Pi

### READY

Signalisiert, dass der ESP32 betriebsbereit ist.

```
READY
```

### FW (Firmware-Version)

Meldet die installierte Firmware-Version.

```
FW selection-panel v2.5.1
```

### PRESS / RELEASE

Taster-Events nach der Entprellung (30 ms). Die ID ist 1-basiert (001-100).

```
PRESS 001
RELEASE 001
```

Gemeldet wird eine Änderung der **Auswahl**, nicht jede Bewegung des Tasters:

- `PRESS` kommt, wenn ein anderer Taster als der aktuell ausgewählte gedrückt wird. Derselbe Taster meldet sich erst nach `LEDCLR` oder nach einem anderen Taster wieder.
- `RELEASE` kommt nur mit `LATCH_SELECTION = false`, sobald kein Taster mehr gedrückt ist. Im Auslieferungszustand (`true`) bleibt die Auswahl nach dem Loslassen bestehen, die Firmware sendet nichts.

### PONG

Antwort auf `PING`.

```
← PING
→ PONG
```

### OK

Der Befehl ist gültig und an den IO-Task übergeben. Die LED folgt im nächsten Zyklus (5 ms).

```
← LEDSET 005
→ OK
```

### ERROR

Fehlermeldung bei ungültigem Befehl oder Parameter.

```
← FOOBAR
→ ERROR UNKNOWN_CMD

← LEDSET 999
→ ERROR INVALID_ID
```

## Befehle Pi → ESP32

### PING

Prüft die Verbindung. Antwort: `PONG`.

```
← PING
→ PONG
```

### STATUS

Fragt den aktuellen Zustand ab. Antwort: aktive Auswahl, Konfiguration und freier Heap, abgeschlossen mit `OK`.

```
← STATUS
→ CURLED 5
→ BTNS 10
→ LEDS 10
→ HEAP 372756
→ MODE PROTOTYPE
→ OK
```

### VERSION

Fragt die Firmware-Version ab.

```
← VERSION
→ FW selection-panel v2.5.1
```

### HELP

Listet verfügbare Befehle auf.

```
← HELP
→ Commands: PING, STATUS, VERSION, HELP
→           LEDSET n, LEDON n, LEDOFF n, LEDCLR, LEDALL
```

### LEDSET

One-Hot-Modus: Schaltet nur die angegebene LED an, alle anderen aus.

```
← LEDSET 003
→ OK

# Ergebnis: Nur LED 3 leuchtet
```

### LEDON

Schaltet eine LED additiv ein (andere bleiben unverändert).

```
← LEDON 003
→ OK

← LEDON 005
→ OK

# Ergebnis: LED 3 und 5 leuchten
```

### LEDOFF

Schaltet eine LED aus (andere bleiben unverändert).

```
← LEDOFF 003
→ OK

# Ergebnis: LED 3 aus, LED 5 bleibt an
```

### LEDCLR

Schaltet alle LEDs aus.

```
← LEDCLR
→ OK

# Ergebnis: Alle LEDs aus
```

### LEDALL

Schaltet alle LEDs an.

```
← LEDALL
→ OK

# Ergebnis: Alle 10 LEDs leuchten
```

## Fehlerbehandlung

| Fehlermeldung | Ursache | Lösung |
|---------------|---------|--------|
| `ERROR UNKNOWN_CMD` | Unbekannter Befehl, Kleinschreibung oder `LEDSET` ganz ohne ID | Befehl prüfen |
| `ERROR INVALID_ID` | ID außerhalb 1 bis `LED_COUNT` (Prototyp: 10) oder keine Zahl | ID-Bereich prüfen |

## Timing

| Parameter | Wert | Beschreibung |
|-----------|------|--------------|
| Baudrate | 115200 | 8N1 |
| Event-Latenz | ca. 30-35 ms | nach dem letzten Prellen: Entprellung + Abtastung |
| Befehl-Antwort | < 5 ms | Typische Antwortzeit |

Die Event-Latenz setzt sich zusammen aus:
- IO-Zyklus: 5 ms (worst case: gerade verpasst)
- Debounce: 30 ms
- Serial: < 1 ms

## Protokoll-Muster

Die Beispiele gelten für den Auslieferungszustand (`LATCH_SELECTION = true`). Der ESP32 schaltet bei jedem `PRESS` zuerst selbst auf die eine LED des Tasters um.

### Echo-Modus (LED folgt Taster)

```python
while True:
    line = ser.readline().decode().strip()
    if line.startswith("PRESS"):
        btn_id = line.split()[1]
        ser.write(f"LEDSET {btn_id}\n".encode())
```

### Toggle-Modus

Nach jedem `PRESS` den ganzen LED-Zustand neu senden. `LEDCLR` löscht dabei die Auswahl, sonst meldet sich derselbe Taster nicht noch einmal. Die LED-Queue der Firmware fasst 8 Befehle und wird alle 5 ms geleert, deshalb die kurze Pause.

```python
import time

led_state = [False] * 10

while True:
    line = ser.readline().decode().strip()
    if line.startswith("PRESS"):
        btn_id = int(line.split()[1])
        led_state[btn_id - 1] = not led_state[btn_id - 1]
        
        ser.write(b"LEDCLR\n")
        for led_id, an in enumerate(led_state, start=1):
            if an:
                ser.write(f"LEDON {led_id:03d}\n".encode())
                time.sleep(0.005)
```

### Sequenz-Modus

```python
sequence = []
MAX_LEN = 5

while True:
    line = ser.readline().decode().strip()
    if line.startswith("PRESS"):
        btn_id = int(line.split()[1])
        sequence.append(btn_id)
        
        if len(sequence) > MAX_LEN:
            sequence.pop(0)
        
        # Alle LEDs der Sequenz anzeigen
        ser.write(b"LEDCLR\n")
        for led_id in sequence:
            ser.write(f"LEDON {led_id:03d}\n".encode())
```

## Erweiterung für 100 Buttons

Das Protokoll skaliert automatisch auf 100 Taster/LEDs. Die ID-Formatierung (3-stellig) unterstützt Werte von 001 bis 100.

```
PRESS 042
LEDSET 099
```

## Debug-Modus

Mit `SERIAL_PROTOCOL_ONLY = false` in config.h werden zusätzliche Debug-Informationen ausgegeben. Ereignisse beginnen dann mit `>>> `, danach folgen mehrere Debug-Zeilen:

```
>>> PRESS 001
---
BTN RAW:    IC0: 01111111 (0x7F) | IC1: 11111111 (0xFF)
BTN DEB:    IC0: 01111111 (0x7F) | IC1: 11111111 (0xFF)
Active LED (One-Hot): 1
LED STATE:  IC0: 00000001 (0x01) | IC1: 00000000 (0x00)
Pressed: 1
```

Der Server versteht dieses Format nicht. Für den Betrieb mit `server.py` immer `SERIAL_PROTOCOL_ONLY = true` verwenden.

## Beispiel-Session

Vollständige Beispiel-Kommunikation:

```
# ESP32 startet
→ READY
→ FW selection-panel v2.5.1

# Pi prüft Verbindung
← PING
→ PONG

# Pi fragt Status ab
← STATUS
→ CURLED 0
→ BTNS 10
→ LEDS 10
→ HEAP 372756
→ MODE PROTOTYPE
→ OK

# Benutzer drückt Taster 3
→ PRESS 003

# LED 3 leuchtet schon (vom ESP32 geschaltet), LEDSET ist möglich, aber unnötig
← LEDSET 003
→ OK

# Benutzer lässt Taster 3 los: keine Meldung (LATCH_SELECTION = true)

# Benutzer drückt Taster 7
→ PRESS 007

# Pi schaltet auf LED 7 um
← LEDSET 007
→ OK

# Pi schaltet zusätzlich LED 1 an
← LEDON 001
→ OK

# Pi schaltet alle LEDs aus
← LEDCLR
→ OK

# Pi schaltet alle LEDs an
← LEDALL
→ OK

# Ungültiger Befehl
← FOOBAR
→ ERROR UNKNOWN_CMD
```

---

# Teil 2: WebSocket-Protokoll (Server ↔ Browser)

Der Server kommuniziert mit dem Browser-Dashboard über WebSocket. Die Verbindung erfolgt zu `ws://host:8080/ws` (oder `wss://` bei HTTPS).

## Server → Browser

### play

Startet die Medien-Wiedergabe für eine Button-ID.

```json
{"type": "play", "id": 3}
```

Der Browser zeigt das entsprechende Bild (`/media/003.jpg`) und spielt das Audio (`/media/003.mp3`) ab.

### stop

Stoppt die aktuelle Wiedergabe.

```json
{"type": "stop"}
```

## Browser → Server

### ended

Signalisiert, dass das Audio für eine ID beendet ist.

```json
{"type": "ended", "id": 3}
```

Der Server sendet daraufhin `LEDCLR` an den ESP32.

### ping

Heartbeat zur Verbindungsprüfung (optional).

```json
{"type": "ping"}
```

## WebSocket-Ablauf

```
Browser                      Server                       ESP32
   │                            │                            │
   │◀── WebSocket Connect ──────│                            │
   │                            │                            │
   │                            │◀──── PRESS 003 ────────────│
   │                            │                            │
   │◀── {"type":"play","id":3} ─│                            │
   │                            │                            │
   │    [Audio spielt...]       │                            │
   │                            │                            │
   │── {"type":"ended","id":3} ▶│                            │
   │                            │                            │
   │                            │───── LEDCLR ──────────────▶│
   │                            │                            │
```

## HTTP-Endpoints

Der Server bietet zusätzliche HTTP-Endpoints:

| Endpoint | Beschreibung | Beispiel-Antwort |
|----------|--------------|------------------|
| `GET /` | Dashboard (index.html) | HTML |
| `GET /status` | Server-Status | `{"version":"2.6.0","serial_connected":true,...}` |
| `GET /health` | Health-Check (200/503) | `{"status":"healthy","serial":true,"media_complete":true}` |
| `GET /test/play/{id}` | Simuliert Tastendruck | `OK: play 3` |
| `GET /test/stop` | Stoppt Wiedergabe | `OK: stopped` |
| `GET /static/` | Statische Dateien | JS, CSS, Favicon |
| `GET /media/` | Medien-Dateien | 001.jpg, 001.mp3 |

### Status-Endpoint

```bash
curl http://raspberrypi.local:8080/status | jq
```

```json
{
  "version": "2.6.0",
  "mode": "prototype",
  "num_media": 10,
  "current_button": 3,
  "ws_clients": 2,
  "serial_connected": true,
  "serial_port": "/dev/serial/by-id/...",
  "media_missing": 0,
  "missing_files": [],
  "esp32_local_led": true
}
```

## Besonderheit: ESP32 setzt LED lokal

Mit `ESP32_SETS_LED_LOCALLY = True` (Standard) setzt der ESP32 bei Tastendruck die LED selbst. Der Server muss dann nicht `LEDSET` senden – er sendet nur `LEDCLR` wenn das Audio beendet ist.

Die LED leuchtet damit im selben Zyklus, in dem die Entprellung endet, ohne Umweg über den Pi. Meldet kein Browser `ended`, etwa weil „Sound aktivieren“ fehlt, bleibt sie an.

---

*Stand: 2026-12-29 | Version 2.6.0*
