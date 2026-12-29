# Selection Panel: Architektur-Übersicht

Version 2.5.3 | Phase 7 (Raspberry Pi Integration) | Stand: 2026-12-29

## Systemkontext

Das Selection Panel verbindet 10 Taster und 10 LEDs über einen ESP32-S3 mit einem Raspberry Pi 5. Der Pi steuert Multimedia-Wiedergabe, der ESP32 übernimmt die Echtzeit-I/O.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              RASPBERRY PI 5                                 │
│                    Python-Server + Web-Dashboard                            │
│              (Serial: /dev/serial/by-id/usb-Espressif*)                     │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │ USB-CDC @ 115200 Baud
              ┌───────────────────┴───────────────────┐
              │         SERIAL PROTOKOLL              │
              │  ESP→Pi: READY, PRESS 001, OK, PONG   │
              │  Pi→ESP: LEDSET 001, LEDON, LEDOFF... │
              └───────────────────┬───────────────────┘
                                  │
┌─────────────────────────────────┴───────────────────────────────────────────┐
│                           ESP32-S3 (XIAO)                                   │
│                      FreeRTOS Dual-Core @ 240 MHz                           │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐                      ┌─────────────────┐               │
│  │   io_task       │ ────LogEvent────▶    │  serial_task    │               │
│  │   (Prio 5)      │      Queue           │   (Prio 2)      │               │
│  │   5 ms Periode  │ ◀──LedCallback────── │                 │               │
│  └────────┬────────┘                      └─────────────────┘               │
│           │                                                                 │
│  ┌────────┴────────────────────────────┐                                    │
│  │           LOGIC LAYER               │                                    │
│  │  ┌─────────────┐  ┌─────────────┐   │                                    │
│  │  │  Debouncer  │  │  Selection  │   │                                    │
│  │  │  30 ms/Btn  │─▶│ Last-Press  │   │                                    │
│  │  │  Zeitbasiert│  │ Wins + Latch│   │                                    │
│  │  └─────────────┘  └─────────────┘   │                                    │
│  └────────┬────────────────────────────┘                                    │
│           │                                                                 │
│  ┌────────┴────────────────────────────┐                                    │
│  │          DRIVER LAYER               │                                    │
│  │  ┌─────────────┐  ┌─────────────┐   │                                    │
│  │  │   Cd4021    │  │   Hc595     │   │                                    │
│  │  │ Taster-In   │  │ LED-Out     │   │                                    │
│  │  └──────┬──────┘  └──────┬──────┘   │                                    │
│  └─────────┼────────────────┼──────────┘                                    │
│            │                │                                               │
│  ┌─────────┴────────────────┴──────────┐                                    │
│  │        HAL: SpiBus + SpiGuard       │                                    │
│  │         Mutex-geschützt             │                                    │
│  └─────────────────┬───────────────────┘                                    │
└────────────────────┼────────────────────────────────────────────────────────┘
                     │ SPI-Bus (shared)
┌────────────────────┴────────────────────────────────────────────────────────┐
│                         HARDWARE                                            │
│  ┌─────────────┐                           ┌─────────────┐                  │
│  │  CD4021B    │  ←── 10× Taster           │  74HC595    │ ──→ 10× LEDs    │
│  │  (PISO)     │      (Active-Low)         │  (SIPO)     │     (5 mm)      │
│  └─────────────┘                           └─────────────┘                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Schichtenmodell

Die Firmware folgt einem strikten Schichtenmodell. Jede Schicht kennt nur die darunterliegende:

| Schicht | Verzeichnis | Verantwortung |
|---------|-------------|---------------|
| Entry   | `main.cpp`  | Queue erstellen, Tasks starten |
| App     | `src/app/`  | FreeRTOS Tasks (io_task, serial_task) |
| Logic   | `src/logic/`| Debouncing, Selection-Logik |
| Driver  | `src/drivers/` | CD4021B, 74HC595 Ansteuerung |
| HAL     | `src/hal/`  | SPI-Bus Abstraktion mit Mutex |

## Datenfluss

Ein Tastendruck durchläuft folgende Stationen:

```
  Hardware           Driver            Logic              App             Serial
     │                  │                │                  │                │
     │   Parallel Load  │                │                  │                │
  CD4021B ──────────▶ read_raw() ─────▶ raw[2] ────────────┐                │
     │                  │                │                  │                │
     │                  │         Debouncer.update()       │                │
     │                  │                │                  │                │
     │                  │                ▼                  │                │
     │                  │           deb[2] ────────────────┐                │
     │                  │                │                  │                │
     │                  │         Selection.update()       │                │
     │                  │                │                  │                │
     │                  │                ▼                  │                │
     │                  │           active_id ─────────────┼───▶ LogEvent   │
     │                  │                │                  │        │       │
     │                  │                ▼                  │        │       │
     │                  │           led[2] ────────────────┘        │       │
     │                  │                │                          │       │
     │   Latch Pulse    │                │                          ▼       │
  74HC595 ◀──────────write() ◀───────────┘                     xQueueSend   │
     │                  │                                          │       │
     │                  │                                          ▼       │
     │                  │                                    serial_task    │
     │                  │                                          │       │
     │                  │                                          ▼       │
     │                  │                                   "PRESS 001\n" ──▶ Pi
```

## Timing-Diagramm

Die zeitlichen Zusammenhänge im System:

```
Zeit (ms)    0     5    10    15    20    25    30    35    40
             │     │     │     │     │     │     │     │     │
io_task      ├─R─W─┼─R─W─┼─R─W─┼─R─W─┼─R─W─┼─R─W─┼─R─W─┼─R─W─┤
             │     │     │     │     │     │     │     │     │
Taster       ════╗ │     │     │     │     │     │     │     │
gedrückt         ║ │     │     │     │     │     │     │     │
             ════╝ │     │     │     │     │     │     │     │
                   │     │     │     │     │     │     │     │
Debounce     ─────────────────────────────╗                   │
(30 ms)                                   ║                   │
             ─────────────────────────────╝                   │
                                          │                   │
LogEvent                                  ├──▶ Queue          │
                                          │                   │
PRESS 001                                 └──────────────────▶│ Serial

R = CD4021B Read (500 kHz SPI, ~32 µs)
W = 74HC595 Write (1 MHz SPI, ~16 µs)
```

## Kernkonzepte

### Gemeinsamer SPI-Bus

CD4021B und 74HC595 teilen sich einen SPI-Bus, verwenden aber unterschiedliche Modi:

| Chip | Funktion | SPI-Modus | Taktfrequenz | Bit-Ordnung |
|------|----------|-----------|--------------|-------------|
| CD4021B | Taster einlesen | MODE1 (CPOL=0, CPHA=1) | 500 kHz | MSB-first |
| 74HC595 | LEDs ansteuern | MODE0 (CPOL=0, CPHA=0) | 1 MHz | MSB-first |

Der `SpiGuard` (RAII-Pattern) stellt sicher, dass Transaktionen korrekt beendet werden:

```cpp
{
    SpiGuard g(bus, settings);  // lock() + beginTransaction()
    SPI.transfer(data);
}  // Automatisch: endTransaction() + unlock()
```

### Bit-Adressierung

Die Hardware-Verdrahtung bestimmt das Bit-Mapping:

**CD4021B (Taster):** BTN 1 → PI-8 (Pin 1), BTN 8 → PI-1 (Pin 7)

| Taster-ID | CD4021B PI | Byte | Bit | Formel |
|-----------|------------|------|-----|--------|
| 1 | PI-8 | 0 | 7 | `7 - ((id-1) % 8)` |
| 2 | PI-7 | 0 | 6 | |
| 8 | PI-1 | 0 | 0 | |
| 9 | PI-8 | 1 | 7 | |
| 10 | PI-7 | 1 | 6 | |

**74HC595 (LEDs):** LED 1 → QA, LED 8 → QH

| LED-ID | 74HC595 Q | Byte | Bit | Formel |
|--------|-----------|------|-----|--------|
| 1 | QA | 0 | 0 | `(id-1) % 8` |
| 2 | QB | 0 | 1 | |
| 8 | QH | 0 | 7 | |
| 9 | QA | 1 | 0 | |
| 10 | QB | 1 | 1 | |

**Code in `bitops.h`:**

```cpp
// Taster zählen vom höchsten Bit abwärts, LEDs vom niedrigsten aufwärts
static inline uint8_t btn_byte(uint8_t id) { return (id - 1) / 8; }
static inline uint8_t btn_bit(uint8_t id)  { return 7 - ((id - 1) % 8); }

static inline uint8_t led_byte(uint8_t id) { return (id - 1) / 8; }
static inline uint8_t led_bit(uint8_t id)  { return (id - 1) % 8; }
```

### First-Bit-Problem (CD4021B)

Nach dem Parallel-Load liegt PI-8 (das MSB, also BTN 1) sofort am Q8-Ausgang, bevor der erste Clock kommt. SPI samplet aber erst nach der ersten Flanke. Die Lösung: Das erste Bit wird vor dem SPI-Transfer per `digitalRead()` gesichert:

```cpp
void Cd4021::read_raw(SpiBus& bus, uint8_t* out) {
    // 1. Parallel Load
    digitalWrite(PIN_BTN_PS, HIGH);
    delayMicroseconds(5);
    digitalWrite(PIN_BTN_PS, LOW);
    delayMicroseconds(1);

    // 2. First Bit Rescue: PI-8 (Taster 1) liegt bereits an Q8!
    const uint8_t first_bit = digitalRead(PIN_BTN_MISO) ? 1u : 0u;

    // 3. SPI-Transfer: liefert alles um ein Bit verschoben
    uint8_t rx[BTN_BYTES] = {0};
    {
        SpiGuard guard(bus, spi_settings_);
        for (size_t i = 0; i < BTN_BYTES; ++i) rx[i] = SPI.transfer(0x00);
    }

    // 4. Um ein Bit zurückschieben, first_bit wird MSB von Byte 0
    out[0] = (first_bit << 7) | (rx[0] >> 1);
    for (size_t i = 1; i < BTN_BYTES; ++i) {
        out[i] = ((rx[i - 1] & 0x01) << 7) | (rx[i] >> 1);
    }
}
```

### Zeitbasiertes Debouncing

Jeder Taster hat einen eigenen Timer. Bei Änderung des Rohwerts wird der Timer zurückgesetzt. Erst wenn der Timer 30 ms abgelaufen ist und der Rohwert stabil bleibt, wird der entprellte Zustand übernommen. Diese Methode ist unabhängig von der Abtastrate und erlaubt schnelle Tastenfolgen.

### Selection-Logik

Die Selection-Logik folgt dem "Last Press Wins"-Prinzip: Wird ein neuer Taster gedrückt, überschreibt er die vorherige Auswahl. Mit `LATCH_SELECTION=true` bleibt die Auswahl nach Loslassen bestehen, bis `LEDCLR` eintrifft oder ein anderer Taster gedrückt wird. So lange meldet sich derselbe Taster nicht erneut, und `RELEASE` wird nicht gesendet.

## Konfigurationsparameter

Die wichtigsten Parameter in `config.h`:

| Parameter | Wert | Beschreibung |
|-----------|------|--------------|
| `IO_PERIOD_MS` | 5 | Abtastrate des IO-Tasks (200 Hz) |
| `DEBOUNCE_MS` | 30 | Entprellzeit pro Taster |
| `LATCH_SELECTION` | true | Auswahl bleibt nach Loslassen |
| `PWM_DUTY_PERCENT` | 50 | LED-Helligkeit (0-100%) |
| `LED_REFRESH_EVERY_CYCLE` | true | Kompensiert SPI-Glitches |
| `SERIAL_PROTOCOL_ONLY` | true | Nur Protokoll, keine Debug-Logs |

## Pin-Zuordnung (ESP32-S3 XIAO)

| Pin | Funktion | Chip | Signal |
|-----|----------|------|--------|
| D10 | MOSI | 74HC595 | SER (Data In) |
| D8 | SCK | Beide | SRCLK / CLK (shared) |
| D0 | RCK | 74HC595 | RCLK (Latch) |
| D2 | OE | 74HC595 | Output Enable (PWM) |
| D9 | MISO | CD4021B | Q8 (Data Out) |
| D1 | P/S | CD4021B | Parallel/Serial Load |

## Skalierung auf 100 Buttons

Die Architektur ist für 100 Taster/LEDs vorbereitet:

1. `BTN_COUNT` und `LED_COUNT` auf 100 setzen
2. `BTN_BYTES` und `LED_BYTES` werden automatisch auf 13 berechnet
3. Zusätzliche Schieberegister in Daisy-Chain verkabeln
4. Die Logik-Schicht skaliert automatisch (Bit-Arrays)

| Konfiguration | SPI-Transferzeit | Budget (5 ms) |
|---------------|------------------|---------------|
| 10 Buttons | ~40 µs | 0.8% |
| 100 Buttons | ~320 µs | 6.4% |

---

*Stand: 2026-12-29 | Version 2.5.3*
