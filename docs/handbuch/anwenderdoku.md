---
titel: "Selection Panel: Anwenderdoku"
untertitel: "Anschließen, bedienen, Medien austauschen, Störungen beheben"
tags:
  - selection-panel
  - bedienung
  - raspberry-pi
---

# Überblick

**KI:** Claude Opus 5.6 · **Version:** 2026-12-29

Ein Tastendruck am Panel zeigt im Browser ein Bild und spielt den Ton dazu. Die LED des Tasters leuchtet, bis der Ton zu Ende ist. Das Panel meldet den Tastendruck an den Raspberry Pi, der Bilder und Töne an den Browser liefert:

![Aufbau: Das Panel hängt per USB am Raspberry Pi, der Browser verbindet sich über das Netzwerk](images/aufbau.svg){.hoch}

Vorausgesetzt ist ein eingerichteter Raspberry Pi. Die Ersteinrichtung beschreibt das [README, Abschnitt Schnellstart](https://github.com/unger-robotics/selection_panel#schnellstart).

# Anschließen und starten

1. Das Panel mit einem USB-C-**Datenkabel** an den Raspberry Pi stecken.
2. Das Netzteil einstecken. Der Raspberry Pi fährt von selbst hoch.
3. Ist der Autostart eingerichtet, läuft auch der Server von selbst. Sonst an einem Computer im selben Netz das Terminal öffnen und den Server starten:

```bash
ssh pi@raspberrypi.local
sudo systemctl start selection-panel
```

4. Im Browser `http://raspberrypi.local:8080/` öffnen. Heißt der Raspberry Pi anders, dessen Namen oder IP-Adresse einsetzen, etwa `http://192.168.x.x:8080/`.
5. Auf „Sound aktivieren“ klicken. Browser spielen Ton erst nach einem Klick ab.

![Dashboard nach dem Öffnen: Der rote Punkt bei „Audio“ zeigt, dass der Klick noch fehlt](images/dashboard-start.png){width=75%}

Die Seite lädt alle Bilder und Töne. Sobald „Warte auf Tastendruck...“ erscheint, ist das Panel bereit.

> [!warning] Nach jedem Neuladen wieder klicken
>
> Nach dem Neuladen der Seite ist der Ton wieder gesperrt. Ein Tastendruck schaltet dann nur die LED ein, Bild und Ton bleiben aus.

# Bedienen

Während der Wiedergabe zeigt das Dashboard das Bild, die Nummer des Tasters und den Fortschritt des Tons:

![Beispielansicht mit neutralem Testbild zu Taster 5](images/dashboard-wiedergabe.jpg){width=75%}

So reagiert das Panel:

| Aktion                                   | Wirkung                                                     |
|:-----------------------------------------|:------------------------------------------------------------|
| Taster drücken                           | LED leuchtet, Bild und Ton starten                          |
| anderen Taster drücken                   | laufender Ton bricht ab, der neue startet                   |
| denselben Taster noch einmal drücken     | keine Wirkung, der Ton läuft weiter                         |
| Ton läuft bis zum Ende                   | LED und Bild gehen aus, das Panel wartet                    |
| Leertaste am Gerät mit dem Browser       | hält den Ton an und setzt ihn fort                          |

Mehrere Geräte können das Dashboard gleichzeitig zeigen. Auf jedem ist ein Klick auf „Sound aktivieren“ nötig. Die LED geht aus, sobald das erste Gerät den Ton zu Ende gespielt hat.

Zwei Punkte oben rechts zeigen den Zustand:

| Punkt     | grün                             | rot                              |
|:----------|:---------------------------------|:---------------------------------|
| WebSocket | mit dem Server verbunden         | keine Verbindung zum Server      |
| Audio     | Ton freigegeben                  | „Sound aktivieren“ fehlt noch    |

Das USB-Kabel des Panels darf im Betrieb gezogen werden. Nach dem Einstecken verbindet sich der Server spätestens nach etwa \qty{5}{\second} von selbst.

# Bilder und Töne austauschen

Zu jedem Taster gehören zwei Dateien im Ordner `~/selection_panel/server/media/` auf dem Raspberry Pi:

| Taster | Bild      | Ton       |
|-------:|:----------|:----------|
| 1      | `001.jpg` | `001.mp3` |
| 2      | `002.jpg` | `002.mp3` |
| 10     | `010.jpg` | `010.mp3` |

Damit der Server die Dateien findet, gilt:

- Der Name ist die dreistellige Nummer des Tasters.
- Die Endung heißt genau `.jpg` oder `.mp3`, kleingeschrieben.
- Bild und Ton sind beide nötig. Das Bild bleibt so lange stehen, wie der Ton dauert.

> [!warning] Alte Dateien vorher sichern
>
> Beim Kopieren werden vorhandene Dateien gleichen Namens ohne Rückfrage ersetzt.

Dateien für Taster 3 vom Computer auf den Raspberry Pi kopieren und den Server neu starten:

```bash
scp 003.jpg 003.mp3 pi@raspberrypi.local:~/selection_panel/server/media/
ssh -t pi@raspberrypi.local sudo systemctl restart selection-panel
```

Danach die Seite im Browser neu laden, „Sound aktivieren“ klicken und den Taster drücken.

# Ausschalten

Den Raspberry Pi herunterfahren, bevor das Netzteil gezogen wird. Sonst kann die Speicherkarte beschädigt werden [KI-Ergänzung]:

```bash
ssh -t pi@raspberrypi.local sudo shutdown -h now
```

# Störungen beheben

Unter `http://raspberrypi.local:8080/health` meldet der Server seinen Zustand. In Ordnung ist:

```json
{"status": "healthy", "serial": true, "media_complete": true}
```

`"serial": false` heißt: Der Server erreicht das Panel nicht. `"media_complete": false` heißt: Beim Start fehlte ein Bild oder ein Ton.

Häufige Störungen:

| Anzeichen                                          | Ursache                                            | Abhilfe                                                                           |
|:---------------------------------------------------|:---------------------------------------------------|:----------------------------------------------------------------------------------|
| Seite öffnet sich nicht                            | Server läuft nicht oder Gerät ist im falschen Netz | Netz prüfen, IP-Adresse statt Namen versuchen, Server starten                     |
| Punkt „WebSocket“ rot                              | Verbindung zum Server unterbrochen                 | kurz warten, die Seite verbindet sich alle \qty{5}{\second} neu                   |
| LED leuchtet, aber weder Bild noch Ton             | Ton nicht freigegeben                              | „Sound aktivieren“ klicken, dann einen **anderen** Taster drücken                 |
| LED leuchtet, `"serial": false`                    | Ladekabel ohne Datenleitungen                      | Datenkabel verwenden                                                              |
| Taster ohne LED, `"serial": false`                 | Panel ohne Strom                                   | Kabel an beiden Enden prüfen                                                      |
| Taster reagiert nicht, seine LED leuchtet schon    | Auswahl ist noch aktiv                             | Ton zu Ende laufen lassen oder anderen Taster drücken                             |
| „Bild nicht gefunden“ oder kein Ton bei einem Taster | Datei fehlt oder heißt falsch                    | Namen und Endung prüfen, Server neu starten                                       |

Bleibt die Störung, den Server neu starten und seine letzten Meldungen ansehen:

```bash
ssh pi@raspberrypi.local
sudo systemctl restart selection-panel
journalctl -u selection-panel -n 50
```
