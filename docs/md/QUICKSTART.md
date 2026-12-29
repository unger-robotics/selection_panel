# Quickstart: Selection-Panel

Server + Dashboard in 5 Minuten. Bedienung und Störungen: [Anwenderdoku](../handbuch/anwenderdoku.md).

| Stand | 2026-12-29 |
|-------|------------|
| Version | 2.6.0 |
| Status | ✅ Prototyp funktionsfähig |

---

## Voraussetzungen

- [ ] SSH eingerichtet → [SSH.md](SSH.md)
- [ ] Repository geklont → [GIT.md](GIT.md)
- [ ] ESP32 geflasht → [Firmware bauen und hochladen](FIRMWARE-CODE-GUIDE.md#build-und-upload)

---

## Setup (einmalig)

```bash
ssh raspberrypi
cd ~/selection_panel

python3 -m venv venv
venv/bin/pip install -r server/requirements.txt
```

**Hinweis:** Nur `aiohttp` wird benötigt (kein pyserial mehr).

---

## Server starten

```bash
cd ~/selection_panel/server
source ../venv/bin/activate
python server.py
```

Erwartete Ausgabe:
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

**Mehrere ESP32 am Pi:** Den Port vorher festlegen, sonst nimmt der Server den ersten Treffer: `export SERIAL_PORT=/dev/serial/by-id/usb-Espressif_...` (eigener Pfad aus `ls /dev/serial/by-id/`).

**Dashboard:** `http://raspberrypi.local:8080/`

---

## Dashboard nutzen

1. Dashboard öffnen: `http://raspberrypi.local:8080/`
2. **"Sound aktivieren"** Button klicken (wichtig!)
3. Warten: "Lade Medien... 5/10" → "Warte auf Tastendruck..."
4. Taster drücken → Bild + Ton werden sofort abgespielt
5. LED leuchtet nach der Entprellung (30 ms), Wiedergabe startet aus dem Cache

---

## Testen (ohne Hardware)

```bash
# Wiedergabe simulieren (1-basiert!)
curl http://raspberrypi.local:8080/test/play/1
curl http://raspberrypi.local:8080/test/play/5
curl http://raspberrypi.local:8080/test/play/10

# Status abfragen
curl http://raspberrypi.local:8080/status | jq

# Health-Check
curl http://raspberrypi.local:8080/health | jq

# Wiedergabe stoppen
curl http://raspberrypi.local:8080/test/stop
```

---

## Serial direkt testen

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

# Befehle senden
echo "PING" > $SERIAL_PORT
echo "STATUS" > $SERIAL_PORT
echo "LEDSET 001" > $SERIAL_PORT
echo "LEDCLR" > $SERIAL_PORT
```

---

## Autostart einrichten

Die Unit-Datei `/etc/systemd/system/selection-panel.service` nach der Vorlage in [PI-INTEGRATION.md](PI-INTEGRATION.md#systemd-service) anlegen und dort den eigenen `SERIAL_PORT` eintragen. Danach:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now selection-panel.service
```

**Status prüfen:** `sudo systemctl status selection-panel`

**Logs:** `journalctl -u selection-panel -f`

---

## Troubleshooting

| Problem | Lösung |
|:--------|:-------|
| `ModuleNotFoundError` | `venv/bin/pip install aiohttp` |
| `Permission denied: /dev/ttyACM0` | `sudo usermod -aG dialout $USER` → Neu einloggen |
| `Serial-Port nicht gefunden` | USB-Datenkabel statt Ladekabel verwenden, `ls /dev/serial/by-id/` und `SERIAL_PORT` prüfen |
| Port blockiert | `sudo fuser /dev/ttyACM0` → Prozess beenden |
| Kein Ton | "Sound aktivieren"-Button im Browser klicken |
| Server startet nicht | `journalctl -u selection-panel -f` |
| LED leuchtet, aber kein Bild | "Sound aktivieren" klicken, dann einen anderen Taster drücken |
| Taster nicht erkannt | Serial testen: `cat $SERIAL_PORT` (Server vorher stoppen) |
| Falsche Medien | Prüfen: `ls server/media/` (001.jpg bis 010.jpg) |
| Preload dauert lange | Medien komprimieren oder Concurrency erhöhen |

---

## Medien-Struktur (1-basiert!)

```
server/media/
├── 001.jpg  001.mp3
├── 002.jpg  002.mp3
├── ...
└── 010.jpg  010.mp3
```

**Test-Medien generieren** (10 Paare liegen bereits im Repository):
```bash
./scripts/generate_test_media.sh 10                          # nach server/media-test/
./scripts/generate_test_media.sh 100 server/media --ersetzen  # in server/media, mit Sicherung
```

---

## Latenz-Budget

Gezählt ab dem Ende der Entprellung (30 ms).

| Komponente | Latenz |
|------------|--------|
| ESP32 LED | < 1ms |
| Serial + Server | ~10ms |
| Dashboard (aus Cache) | < 50ms |
| **Gesamt** | **< 70ms** |

---

## Referenz-System

| Komponente | Version |
|:-----------|:--------|
| Raspberry Pi 5 | 4 GB RAM |
| Pi OS | Debian 13 (trixie) |
| Python | 3.13+ |
| aiohttp | 3.9+ |
| ESP32 Firmware | 2.5.1 |
| Server | 2.6.0 |
| Dashboard | 2.5.1 (`app.js`) |

---

## Schnellreferenz

| Aktion | Befehl |
|--------|--------|
| Server starten | `cd server && python server.py` |
| Dashboard | `http://raspberrypi.local:8080/` |
| Status | `curl http://raspberrypi.local:8080/status` |
| Health | `curl http://raspberrypi.local:8080/health` |
| Test Play | `curl http://raspberrypi.local:8080/test/play/5` |
| Serial Monitor | `cat $SERIAL_PORT` (Server vorher stoppen) |
| Service Status | `sudo systemctl status selection-panel` |
| Service Logs | `journalctl -u selection-panel -f` |

---

*Stand: 2026-12-29 | Version 2.6.0*
