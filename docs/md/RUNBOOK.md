# RUNBOOK – Betrieb und Troubleshooting

> Debugging-Checklisten und Testprozeduren. Befehle: siehe [COMMANDS.md](COMMANDS.md)

| Version | 2.5.3 |
|---------|-------|
| Stand | 2026-12-29 |

---

## 1 Schnellstart

```bash
open http://raspberrypi.local:8080/              # Dashboard
curl http://raspberrypi.local:8080/status | jq   # Status
curl http://raspberrypi.local:8080/health        # Health (200/503)
curl http://raspberrypi.local:8080/test/play/5   # Test (1-basiert!)
```

---

## 2 Hardware-Debugging

### CD4021B (Buttons)

| Symptom | Ursache | Lösung |
|---------|---------|--------|
| Keine Events | P/S-Logik invertiert | HIGH = Load, LOW = Shift |
| Falsche Bits | Kaskadierung falsch | Q8 → DS prüfen |
| Instabil | Fehlende Kondensatoren | 100 nF an VDD/VSS |
| Zufällige Trigger | DS floatet (letzter IC) | Pin 11 → VCC |
| Falsche Taster-Zuordnung | Verdrahtung | BTN 1 → PI-8 (Pin 1) |
| First-Bit fehlt | SPI-Timing | First-Bit-Rescue in Firmware |

### 74HC595 (LEDs)

| Symptom | Ursache | Lösung |
|---------|---------|--------|
| Keine LEDs | OE nicht auf GND/PWM | Pin 13 → D2 oder GND |
| Alle LEDs an | SRCLR auf LOW | Pin 10 → VCC |
| Falsche LED | Kaskadierung | QH' → SER prüfen |

### ESP32-S3 XIAO

| Symptom | Ursache | Lösung |
|---------|---------|--------|
| Keine Antwort | USB-Port belegt | Server stoppen: `sudo systemctl stop selection-panel` |
| Kein Upload | Falscher Port | `ls /dev/serial/by-id/` |
| Reboot-Schleife | Watchdog | Firmware prüfen |
| Fragmentierte Serial-Daten | USB-CDC Timing | Firmware ab v2.5.1 mit `Serial.flush()` |
| Panel hat Strom, fehlt aber unter `/dev/serial/by-id/` | Ladekabel ohne Datenleitungen | Datenkabel verwenden, danach `lsusb \| grep -i espressif` |

---

## 3 Serial-Debugging

### Port ermitteln (stabil)

```bash
# Server beenden, der Port verträgt nur ein Programm
sudo systemctl stop selection-panel

# Eigenen Pfad ablesen und einsetzen. Kein Platzhalter mit *: sonst trifft er
# bei mehreren ESP32 auch fremde Geräte.
ls /dev/serial/by-id/
SERIAL_PORT=/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_XX:XX:XX:XX:XX:XX-if00

# Port konfigurieren
stty -F $SERIAL_PORT 115200 raw -echo

# Daten empfangen (Ctrl+C zum Beenden)
cat $SERIAL_PORT

# Erwartete Ausgabe bei Tastendruck:
# PRESS 001
# Loslassen meldet die Firmware nicht (LATCH_SELECTION = true). Derselbe
# Taster meldet sich erst nach LEDCLR oder einem anderen Taster wieder.
```

### Befehle senden

```bash
echo "PING" > $SERIAL_PORT      # → PONG
echo "STATUS" > $SERIAL_PORT    # → CURLED/BTNS/LEDS/HEAP/MODE, OK
echo "VERSION" > $SERIAL_PORT   # → FW selection-panel v2.5.1
echo "LEDSET 001" > $SERIAL_PORT  # LED 1 ein
echo "LEDCLR" > $SERIAL_PORT    # Alle LEDs aus
```

### STATUS-Ausgabe

```
CURLED 5             ← Aktive Auswahl (1-basiert, 0 = keine)
BTNS 10              ← Anzahl Taster (BTN_COUNT)
LEDS 10              ← Anzahl LEDs (LED_COUNT)
HEAP 372756          ← Freier Heap
MODE PROTOTYPE       ← PROTOTYPE (≤10 Taster) oder PRODUCTION
OK
```

### Häufige Serial-Probleme

| Symptom | Ursache | Lösung |
|---------|---------|--------|
| "Permission denied" | Fehlende Rechte | `sudo usermod -aG dialout $USER` → Neu einloggen |
| "Device busy" | Port belegt | `sudo fuser /dev/ttyACM0` → Prozess beenden |
| Fragmentierte Daten | USB-CDC | Firmware ab v2.5.1 verwenden |
| Keine Daten | Falscher Port | `ls /dev/serial/by-id/` prüfen |
| Port ändert sich | Instabiler Pfad | by-id Pfad verwenden |

---

## 4 Browser-Debugging

### Kein Ton

1. "Sound aktivieren"-Button klicken (Autoplay-Sperre)
2. Warten: "Lade Medien... 5/10" → "Warte auf Tastendruck..."
3. Audio-Status muss **grün** werden
4. DevTools → Console auf Fehler prüfen

> **iOS/Safari:** Falls Unlock fehlschlägt, Safari komplett schließen und neu öffnen.
> Dashboard v2.5.1 verwendet AudioContext API mit Preloading.

### WebSocket-Verbindung

DevTools → Network → WS → Messages

| Status-Punkt | Grün | Rot |
|--------------|------|-----|
| WebSocket | Verbunden | Getrennt |
| Audio | Entsperrt | Gesperrt |

### Debug-Panel

Button unten rechts oder `Ctrl+D`:

```
Preloading 10 Medien...
Preload abgeschlossen: 10/10 OK (1823ms)
RX: {"type": "play", "id": 5}
Bild aus Cache: 005 (instant)
Audio aus Cache gestartet: 005 (12ms)
Audio beendet: 5
TX: {"type":"ended","id":5}
```

### Shortcuts

| Taste | Funktion |
|-------|----------|
| `Space` | Play/Pause |
| `Ctrl+D` | Debug-Panel |

---

## 5 Server-Debugging

```bash
# Logs live
journalctl -u selection-panel -f

# Letzte 10 Minuten
journalctl -u selection-panel --since "10 min ago"

# Service-Status
sudo systemctl status selection-panel

# Server manuell starten (für Debugging)
sudo systemctl stop selection-panel
cd ~/selection_panel
SERIAL_PORT=/dev/serial/by-id/usb-Espressif_... venv/bin/python server/server.py
```

### Häufige Server-Probleme

| Symptom | Ursache | Lösung |
|---------|---------|--------|
| `Serial-Port nicht gefunden: …` | Kabel ab, Ladekabel oder falsche Kennung in `SERIAL_PORT` | `ls /dev/serial/by-id/`, dann Unit anpassen und `sudo systemctl daemon-reload` |
| `Serial-Lesefehler: Verbindung getrennt` | USB-Kabel gezogen | einstecken, der Server verbindet sich nach 5 s neu |
| `Mehrere ESP32 gefunden, …` | `SERIAL_PORT` fehlt | eigenen by-id-Pfad setzen |
| Dienst startet immer wieder neu | Sperre belegt | `sudo lslocks \| grep esp32-serial` |
| Taster löst nur einmal aus | kein Browser meldet das Tonende, die Auswahl bleibt aktiv | "Sound aktivieren" klicken, anderen Taster drücken oder `/test/stop` aufrufen |
| Medien fehlen | Falscher Pfad | `ls server/media/` (001.jpg - 010.jpg) |
| WebSocket-Fehler | Client-Absturz | Browser neu laden |
| Health 503 | Serial getrennt | ESP32 Verbindung prüfen |

---

## 6 End-to-End Tests

### Latenz-Test

1. Button drücken
2. **LED-Reaktion:** direkt nach der Entprellung (30 ms), ohne Umweg über den Pi
3. **Dashboard-Wiedergabe:** < 50ms (aus Cache)
4. **Gesamt:** < 70ms, gezählt ab dem Ende der Entprellung

### Preempt-Test

1. Button 5 drücken → LED 5 an, Audio läuft
2. Nach 1 s: Button 3 drücken
3. **Erwartet:** Audio 5 stoppt sofort, LED 3 an, Audio 3 läuft

### One-hot Test

1. Taster 5 drücken
2. Taster 3 drücken
3. **Erwartet:** Nur LED 3 leuchtet

`/test/play/{id}` eignet sich hier nicht: Es startet nur Bild und Ton, die LED schaltet der ESP32 beim echten Tastendruck.

### Ende-Test

1. Audio abspielen lassen
2. Warten bis Ende
3. **Erwartet:** Alle LEDs aus

### Race-Condition Test

1. Button 3 drücken, Audio läuft
2. Kurz vor Ende: Button 5 drücken
3. Audio 3 endet
4. **Erwartet:** LED 5 bleibt an (nicht aus!)

### Reconnect-Test

1. USB-Kabel des Panels ziehen
2. **Erwartet:** Log zeigt `Serial-Lesefehler: Verbindung getrennt`, `/health` liefert 503
3. Kabel einstecken, etwa 5 s warten, Taster drücken
4. **Erwartet:** Log zeigt `Serial verbunden: …`, Bild und Ton starten

### Cache-Test

1. Sound aktivieren → Preload abwarten
2. Button drücken
3. **Erwartet:** Bild + Audio aus Cache (< 50ms)
4. Debug-Panel zeigt "aus Cache"

### Alle-Taster-Test (Prototyp)

```bash
# Jeden Taster einzeln drücken
# Erwartete Zuordnung (1-basiert):
# Taster 1 → Bild 001 + Ton 001
# Taster 2 → Bild 002 + Ton 002
# ...
# Taster 10 → Bild 010 + Ton 010
```

### Stresstest

```bash
for i in {1..200}; do
    curl -s "http://raspberrypi.local:8080/test/play/$((RANDOM % 10 + 1))"
    sleep 0.2
done
```

---

## 7 Deployment-Checkliste

### Hardware
- [ ] ESP32 geflasht (`VERSION` → `FW selection-panel v2.5.1`)
- [ ] 10 Taster verdrahtet und funktionsfähig
- [ ] 10 LEDs verdrahtet und funktionsfähig
- [ ] USB-Kabel ESP32 ↔ Pi verbunden (Daten, nicht nur Laden!)

### Software
- [ ] Repository auf Pi geklont
- [ ] venv erstellt: `python3 -m venv venv`
- [ ] Pakete installiert: `venv/bin/pip install -r server/requirements.txt`
- [ ] `server/server.py` vorhanden (v2.5.3)

### Medien
- [ ] 10 Bilder: `server/media/001.jpg` - `server/media/010.jpg`
- [ ] 10 Audio: `server/media/001.mp3` - `server/media/010.mp3`

### Tests
- [ ] Serial-Test: `cat $SERIAL_PORT` zeigt `PRESS` (Server vorher stoppen)
- [ ] Server startet ohne Fehler
- [ ] Dashboard öffnet sich
- [ ] "Sound aktivieren" funktioniert
- [ ] Preload abgeschlossen ("10/10 OK")
- [ ] Alle 10 Taster erkannt
- [ ] Zuordnung Taster → Medien korrekt
- [ ] LED leuchtet beim Drücken ohne sichtbare Verzögerung
- [ ] Dashboard-Latenz < 50ms
- [ ] Preempt-Test bestanden
- [ ] Reconnect-Test bestanden

### Autostart (optional)
- [ ] systemd-Service nach [PI-INTEGRATION.md](PI-INTEGRATION.md#systemd-service) angelegt, eigener `SERIAL_PORT` eingetragen
- [ ] Service aktiviert: `sudo systemctl enable selection-panel`
- [ ] Reboot-Test bestanden

---

## 8 Nützliche Einzeiler

```bash
# Medien zählen
ls ~/selection_panel/server/media/*.jpg 2>/dev/null | wc -l
ls ~/selection_panel/server/media/*.mp3 2>/dev/null | wc -l

# Service-Status
systemctl is-active selection-panel

# Health-Check
curl -s http://raspberrypi.local:8080/health | jq -r '.status'

# Port-Nutzung prüfen
sudo fuser /dev/ttyACM0

# USB-Geräte
lsusb | grep -i espressif

# Serial-Port finden (stabil)
ls /dev/serial/by-id/

# Firewall öffnen (falls nötig)
sudo ufw allow 8080/tcp

# Server-Version
grep -m1 "^VERSION" ~/selection_panel/server/server.py

# Firmware-Version: Der Server fragt sie nicht ab, sie steht nach einem Neustart
# des ESP32 im Log. Sonst Server stoppen und mit screen "VERSION" eingeben.
journalctl -u selection-panel | grep "Firmware" | tail -1
```

---

## 9 Bekannte Probleme und Lösungen

| Problem | Status | Lösung |
|---------|--------|--------|
| iOS Audio-Unlock fehlgeschlagen | ✅ Behoben | Dashboard v2.5.1 mit AudioContext API |
| ESP32-S3 USB-CDC fragmentiert | ✅ Behoben | Firmware ab v2.5.1 mit `Serial.flush()` |
| pyserial funktioniert nicht | ✅ Behoben | Server v2.5.3 mit `os.open` |
| CD4021B First-Bit-Problem | ✅ Behoben | First-Bit-Rescue in Firmware |
| CD4021B Timing | ✅ Behoben | 5 µs Load-Puls |
| 0-basiert vs 1-basiert | ✅ Behoben | Durchgängig 1-basiert |
| LED-Latenz durch Roundtrip | ✅ Behoben | ESP32 schaltet die LED selbst |
| Dashboard-Latenz | ✅ Behoben | Dashboard v2.5.1 (Preload < 50ms) |
| Serial-Pfad instabil | ✅ Behoben | by-id Pfad verwenden |
| Server blieb nach gezogenem USB-Kabel hängen | ✅ Behoben | Reconnect nach 5 s (`POLLHUP`, `O_NOCTTY`) |

---

*Stand: 2026-12-29 | Version 2.5.3*
