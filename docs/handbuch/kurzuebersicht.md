---
titel: "Selection Panel: Kurzübersicht"
untertitel: "Was es macht und wie ich es starte"
tags:
  - selection-panel
  - schnellstart
---

# Was macht das Projekt?

**KI:** Claude Opus 5.6 · **Version:** 2026-12-29

Zu jedem der zehn Taster gehören ein Bild und ein Ton. Beispiel Taster 3:

![Vom Tastendruck zum Bild. Ein anderer Taster unterbricht den laufenden Ton](images/kurz-ablauf.svg){.hoch}

# Wie starte ich es?

Ist der Raspberry Pi eingerichtet, genügen fünf Schritte:

![Fünf Schritte bis zum ersten Tastendruck](images/kurz-start.svg){.hoch}

Schritt 3 im Terminal eines Computers im selben Netz (entfällt mit Autostart):

```bash
ssh -t pi@raspberrypi.local sudo systemctl start selection-panel
```

In Schritt 4 `http://raspberrypi.local:8080/` öffnen, nach Schritt 5 Taster drücken.

| Es klappt nicht?        | Abhilfe                                          |
|:------------------------|:-------------------------------------------------|
| Seite öffnet sich nicht | Schritt 3 wiederholen oder IP-Adresse eingeben   |
| LED an, aber kein Bild  | Schritt 5 nachholen, **anderen** Taster drücken  |
| LED bleibt aus          | USB-Kabel an beiden Enden prüfen                 |
