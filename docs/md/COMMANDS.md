# COMMANDS – Entwickler-Referenz

> Deployment, Build, Test und Diagnose-Befehle.

| Version | 2.6.0 |
|---------|-------|
| Stand | 2026-12-29 |

---

## 1 Schnellreferenz

| Aktion | Befehl |
|--------|--------|
| Server starten | `venv/bin/python server/server.py` |
| Dashboard | `http://raspberrypi.local:8080/` |
| Status | `curl http://raspberrypi.local:8080/status \| jq` |
| Health | `curl http://raspberrypi.local:8080/health` |
| Test-Play | `curl http://raspberrypi.local:8080/test/play/5` |
| Serial-Monitor | `cat $SERIAL_PORT` (Server vorher stoppen) |
| Firmware flashen | `pio run -t upload` |
| Service Status | `sudo systemctl status selection-panel` |
| Service Logs | `journalctl -u selection-panel -f` |

---

## 2 Server starten

> **URL-Hinweis:** `raspberrypi` ist der Standard-Hostname von Raspberry Pi OS, bei anderem Hostnamen ersetzen.
> `raspberrypi.local` funktioniert per mDNS auf allen Geräten (Mac, iPhone, iPad).
> Alternative: IP-Adresse direkt verwenden (`http://192.168.x.x:8080/`)

```bash
# Auf dem Pi
ssh raspberrypi
cd ~/selection_panel/server
source ../venv/bin/activate
python server.py
```

**Erwartete Ausgabe:**

```
==================================================
Auswahlpanel Server v2.6.0 (PROTOTYPE)
==================================================
Medien: 10 erwartet (IDs: 001-010)
Taster: 1-10 (1-basiert)
Serial: automatisch (/dev/serial/by-id/usb-Espressif*, Fallback /dev/ttyACM0)
HTTP:   http://0.0.0.0:8080/
ESP32 lokale LED: JA
==================================================
Medien-Validierung: 10/10 vollstaendig
==================================================
Serial verbunden: /dev/serial/by-id/usb-Espressif...
```

---

## 3 Serial direkt testen

Vorher den Server beenden (`sudo systemctl stop selection-panel`), der Port verträgt nur ein Programm.

### 3.1 Serial-Port finden (by-id empfohlen)

```bash
# Stabiler Pfad (empfohlen)
ls -la /dev/serial/by-id/

# Fallback
ls -la /dev/ttyACM*
```

### 3.2 Empfangen (ohne Server)

```bash
# Port konfigurieren (by-id Pfad verwenden)
# Eigenen Pfad ablesen und einsetzen. Kein Platzhalter mit *: sonst trifft er
# bei mehreren ESP32 auch fremde Geräte.
ls /dev/serial/by-id/
SERIAL_PORT=/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_XX:XX:XX:XX:XX:XX-if00
stty -F $SERIAL_PORT 115200 raw -echo

# Serial-Monitor (Ctrl+C zum Beenden)
cat $SERIAL_PORT
```

### 3.3 Befehle senden

```bash
# Verbindungstest
echo "PING" > $SERIAL_PORT
echo "STATUS" > $SERIAL_PORT
echo "VERSION" > $SERIAL_PORT
echo "HELP" > $SERIAL_PORT
```

### 3.4 LED-Befehle (1-basiert!)

```bash
# Einzelne LED (one-hot)
echo "LEDSET 001" > $SERIAL_PORT   # LED 1 ein
echo "LEDSET 005" > $SERIAL_PORT   # LED 5 ein
echo "LEDSET 010" > $SERIAL_PORT   # LED 10 ein

# Additiv
echo "LEDON 001" > $SERIAL_PORT    # LED 1 ein (additiv)
echo "LEDON 002" > $SERIAL_PORT    # LED 2 ein (additiv)
echo "LEDOFF 001" > $SERIAL_PORT   # LED 1 aus

# Alle LEDs
echo "LEDALL" > $SERIAL_PORT       # Alle ein
echo "LEDCLR" > $SERIAL_PORT       # Alle aus
```

### 3.5 Diagnose-Befehle

```bash
# Status abfragen
echo "STATUS" > $SERIAL_PORT
# Ausgabe:
# CURLED 5          ← Aktive Auswahl (1-basiert, 0 = keine)
# BTNS 10           ← Anzahl Taster (BTN_COUNT)
# LEDS 10           ← Anzahl LEDs (LED_COUNT)
# HEAP 372756       ← Freier Heap
# MODE PROTOTYPE    ← PROTOTYPE (≤10 Taster) oder PRODUCTION
# OK

# Unbekannte Befehle beantwortet die Firmware mit: ERROR UNKNOWN_CMD
```

### 3.6 Screen (interaktiv)

```bash
screen $SERIAL_PORT 115200
```

**Beenden:** `Ctrl+A`, dann `K`, dann `Y`

---

## 4 HTTP-Endpoints

```bash
# Status (JSON)
curl http://raspberrypi.local:8080/status | jq

# Health-Check (200 = healthy, 503 = degraded)
curl -w "%{http_code}" http://raspberrypi.local:8080/health

# Tastendruck simulieren (1-basiert!)
curl http://raspberrypi.local:8080/test/play/1
curl http://raspberrypi.local:8080/test/play/5
curl http://raspberrypi.local:8080/test/play/10

# Wiedergabe stoppen
curl http://raspberrypi.local:8080/test/stop
```

### Status-Response (v2.6.0)

```json
{
  "version": "2.6.0",
  "mode": "prototype",
  "num_media": 10,
  "current_button": 5,
  "ws_clients": 1,
  "serial_connected": true,
  "serial_port": "/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_...",
  "media_missing": 0,
  "missing_files": [],
  "esp32_local_led": true
}
```

---

## 5 Deployment (Mac → Pi)

### 5.1 Mit rsync

```bash
cd ~/selection_panel

rsync -avz --delete \
    --exclude='firmware' \
    --exclude='hardwaretest' \
    --exclude='venv' \
    --exclude='.git' \
    --exclude='__pycache__' \
    . pi@raspberrypi.local:~/selection_panel/
```

| Flag | Bedeutung |
|------|-----------|
| `-a` | Archiv-Modus (Rechte, Zeiten erhalten) |
| `-v` | Verbose (zeigt Dateien) |
| `-z` | Komprimiert Übertragung |
| `--delete` | Löscht Dateien auf Ziel, die lokal nicht existieren, auch eigene Medien in `server/media/` |

Vorher mit `rsync -avzn …` prüfen, was sich ändert.

### 5.2 Mit Git (empfohlen)

```bash
# Auf dem Mac
git add -A && git commit -m "..." && git push

# Auf dem Pi
ssh raspberrypi "cd ~/selection_panel && git pull --ff-only && sudo systemctl restart selection-panel"
```

---

## 6 Server-Steuerung (systemd)

```bash
# Starten
sudo systemctl start selection-panel

# Stoppen
sudo systemctl stop selection-panel

# Neu starten
sudo systemctl restart selection-panel

# Status prüfen
sudo systemctl status selection-panel

# Autostart aktivieren
sudo systemctl enable selection-panel

# Autostart deaktivieren
sudo systemctl disable selection-panel
```

### 6.1 Logs (journalctl)

```bash
# Live-Logs
journalctl -u selection-panel -f

# Letzte 50 Zeilen
journalctl -u selection-panel -n 50

# Letzte Stunde
journalctl -u selection-panel --since "1 hour ago"

# Heute
journalctl -u selection-panel --since today
```

---

## 7 Firmware flashen (Mac)

```bash
cd ~/selection_panel/firmware

# Kompilieren
pio run

# Flashen
pio run -t upload

# Serial-Monitor (PlatformIO)
pio device monitor

# Flash + Monitor
pio run -t upload -t monitor

# Clean Build
pio run -t clean
```

---

## 8 Medien verwalten

### 8.1 Prüfen (1-basiert: 001-010)

```bash
# Auf dem Pi
cd ~/selection_panel

# Medien auflisten
ls -la server/media/

# Medien-Check
for i in $(seq -w 1 10); do
    echo -n "0$i: "
    [ -f "server/media/0$i.jpg" ] && echo -n "JPG✓ " || echo -n "JPG✗ "
    [ -f "server/media/0$i.mp3" ] && echo -n "MP3✓" || echo -n "MP3✗"
    echo
done

# Anzahl prüfen
ls server/media/*.jpg 2>/dev/null | wc -l
ls server/media/*.mp3 2>/dev/null | wc -l
```

### 8.2 Generieren

```bash
# Test-Medien generieren (auf Mac) – schreibt nach server/media-test/
./scripts/generate_test_media.sh 10    # Prototyp
./scripts/generate_test_media.sh 100   # Produktion

# Direkt in server/media einsetzen; bisherige Medien → server/media.vorher-<Zeitstempel>/
./scripts/generate_test_media.sh 100 server/media --ersetzen
```

Der Generator erzeugt und prüft alles in einem Zwischenordner; bei einem Fehler bleibt das Ziel unverändert.

---

## 9 Diagnose

### 9.1 USB / Serial

```bash
# USB-Geräte
ls -la /dev/serial/by-id/
lsusb | grep -i espressif

# Wer nutzt den Serial-Port?
sudo fuser -v $SERIAL_PORT

# Port freigeben (falls blockiert)
sudo systemctl stop selection-panel
sudo systemctl stop microros-agent.service  # falls vorhanden
```

### 9.2 Netzwerk

```bash
# IP-Adressen
ip addr | grep 192.168
hostname -I

# Hostname
hostname
```

### 9.3 Python

```bash
# Python-Version
python3 --version

# Pakete im venv
~/selection_panel/venv/bin/pip list

# Detailliert
~/selection_panel/venv/bin/pip freeze
```

### 9.4 System-Info

```bash
# Pi Hardware-Modell
cat /proc/device-tree/model

# Pi OS Version
cat /etc/os-release

# Kernel
uname -r

# Speicherplatz
df -h /

# RAM
free -h

# Alles auf einmal
echo "=== Pi Modell ===" && cat /proc/device-tree/model && \
echo -e "\n=== OS ===" && cat /etc/rpi-issue
```

---

## 10 Schnelltest (Komplettablauf)

```bash
# 1. Server starten (Terminal 1)
ssh raspberrypi
cd ~/selection_panel/server && source ../venv/bin/activate && python server.py

# 2. Dashboard öffnen (Mac)
open http://raspberrypi.local:8080/

# 3. Sound aktivieren (Button im Browser klicken)
#    → Medien werden vorgeladen ("Lade Medien... 5/10")

# 4. Alle 10 Taster durchdrücken
#    → Jeder Taster sollte Bild + Ton abspielen
#    → LED leuchtet nach der Entprellung (30 ms)
#    → Wiedergabe startet aus Cache (< 50ms)

# 5. Status prüfen
curl http://raspberrypi.local:8080/status | jq
```

---

## 11 Erwartete Ausgaben

### Server-Log (erfolgreich)

```
Button 1 gedrueckt
Wiedergabe 1 beendet -> LEDs aus
```

### Dashboard Debug-Panel

```
Preloading 10 Medien...
Preload abgeschlossen: 10/10 OK (1823ms)
RX: {"type": "play", "id": 1}
Bild aus Cache: 001 (instant)
Audio aus Cache gestartet: 001 (12ms)
Audio beendet: 1
TX: {"type":"ended","id":1}
```

### Serial (cat $SERIAL_PORT)

```
PRESS 001
```

### Status-Endpoint

```json
{
  "version": "2.6.0",
  "mode": "prototype",
  "num_media": 10,
  "current_button": null,
  "ws_clients": 1,
  "serial_connected": true,
  "esp32_local_led": true
}
```
