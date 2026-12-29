# USB-Port und HTTP-Port mit anderen Projekten teilen

Beispiel: drei Projekte auf einem Raspberry Pi 5, die denselben ESP32-Port nutzen können.

## Ziel

* **Serial-Port** (ESP32) darf immer nur von **einem** Prozess genutzt werden.
* **HTTP-Ports** müssen eindeutig sein (sonst `Errno 98`).

## SSOT: Serial + Lock

**Device (stabil):**

```bash
/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_XX:XX:XX:XX:XX:XX-if00
```

**Lockfile:**

```bash
/var/lock/esp32-serial.lock
```

`/var/lock` ist auf Raspberry Pi OS ein Symlink auf `/run/lock`.

Hängen mehrere ESP32 am Pi, hat jeder einen eigenen by-id-Pfad. Den des Panels in `selection-panel.service` als `Environment=SERIAL_PORT=…` eintragen. Ohne diese Angabe nimmt der Server den ersten Treffer und öffnet womöglich den Port eines anderen Geräts.

## Projekte (Serial + HTTP)

| Projekt                 | Prozess                   | Start          | Serial-Lock           | HTTP   |
|-------------------------|---------------------------|----------------|-----------------------|--------|
| Selection Panel         | `selection-panel.service` | systemd        | `flock -n`            | `8080` |
| embedded_projekt Bridge | `embedded-bridge.service` | systemd        | `flock -n`            | `8081` |
| AMR micro-ROS Agent     | `microros_agent`          | Docker Compose | `flock` (blockierend) | —      |

### Boot-Default

Höchstens einen der beiden Dienste auf **enabled** stellen, sonst konkurrieren sie nach dem Start um die Sperre. `systemctl is-enabled selection-panel embedded-bridge` zeigt den Stand.

## Sanity Checks

```bash
# HTTP Listener
sudo ss -ltnp | egrep ':8080|:8081' || true

# Serial-Lock
sudo lslocks | grep esp32-serial || true

# Serial-Port belegt?
sudo fuser -v /dev/ttyACM0 || true
```

Optional `lsof` installieren:

```bash
sudo apt update
sudo apt install -y lsof
```

## Switching (ohne Reboot)

### → embedded_projekt (UI :8081)

```bash
# AMR aus (falls läuft)
cd /home/pi/amr/docker
sudo docker compose -p docker stop microros_agent

# Selection Panel aus (falls läuft)
sudo systemctl stop selection-panel.service

# embedded Bridge an
sudo systemctl start embedded-bridge.service
sudo journalctl -u embedded-bridge.service -f
# Browser: http://raspberrypi.local:8081/
```

### → Selection Panel (UI :8080)

```bash
sudo systemctl stop embedded-bridge.service
sudo systemctl start selection-panel.service
sudo journalctl -u selection-panel.service -f
# Browser: http://raspberrypi.local:8080/
```

### → AMR micro-ROS Agent

```bash
sudo systemctl stop embedded-bridge.service
sudo systemctl stop selection-panel.service

cd /home/pi/amr/docker
sudo docker compose -p docker up -d microros_agent
sudo docker compose -p docker logs -f microros_agent
```

## Boot-Modus umstellen (einmalig)

### Default = embedded_projekt

```bash
sudo systemctl disable selection-panel.service
sudo systemctl enable embedded-bridge.service
```

### Default = selection-panel

```bash
sudo systemctl disable embedded-bridge.service
sudo systemctl enable selection-panel.service
```

