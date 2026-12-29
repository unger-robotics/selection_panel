# Selection Panel: Firmware Code Guide

Firmware 2.5.1 | ESP32-S3 (XIAO) + FreeRTOS | Stand: 2026-12-29

## Projektstruktur

```
firmware/
├── include/
│   ├── bitops.h        # Bit-Adressierung für Taster/LEDs
│   ├── config.h        # Zentrale Konfiguration
│   └── types.h         # Gemeinsame Datentypen
├── src/
│   ├── main.cpp        # Entry Point
│   ├── app/
│   │   ├── io_task.cpp/.h      # I/O-Verarbeitung
│   │   └── serial_task.cpp/.h  # Protokoll-Handler
│   ├── drivers/
│   │   ├── cd4021.cpp/.h       # Taster-Schieberegister
│   │   └── hc595.cpp/.h        # LED-Schieberegister
│   ├── hal/
│   │   └── spi_bus.cpp/.h      # SPI-Abstraktion
│   └── logic/
│       ├── debounce.cpp/.h     # Entprellung
│       └── selection.cpp/.h    # Auswahl-Logik
└── platformio.ini
```

## Schichtenmodell

Die Firmware folgt einem strikten Schichtenmodell. Abhängigkeiten zeigen nur nach unten:

```
┌─────────────────────────────────────────────────────┐
│                    main.cpp                         │
│           Queue erstellen, Tasks starten            │
└─────────────────────────┬───────────────────────────┘
                          │
┌─────────────────────────┴───────────────────────────┐
│                    app/                             │
│        io_task.cpp          serial_task.cpp         │
│     (Hardware-Zyklus)     (Protokoll-Handler)       │
└─────────────────────────┬───────────────────────────┘
                          │
┌─────────────────────────┴───────────────────────────┐
│                   logic/                            │
│      debounce.cpp              selection.cpp        │
│   (Zeitbasierte Entprellung)  (One-Hot Auswahl)     │
└─────────────────────────┬───────────────────────────┘
                          │
┌─────────────────────────┴───────────────────────────┐
│                  drivers/                           │
│        cd4021.cpp               hc595.cpp           │
│    (Taster-Schieberegister) (LED-Schieberegister)   │
└─────────────────────────┬───────────────────────────┘
                          │
┌─────────────────────────┴───────────────────────────┘
│                    hal/                             │
│                  spi_bus.cpp                        │
│           (Mutex-geschützte SPI-Abstraktion)        │
└─────────────────────────────────────────────────────┘
```

## Modul-Referenz

### config.h – Zentrale Konfiguration

Alle Hardware- und Timing-Parameter an einer Stelle:

```cpp
// Anzahl der Ein-/Ausgänge
constexpr uint8_t BTN_COUNT = 10;
constexpr uint8_t LED_COUNT = 10;

// Bytes für Bit-Arrays (aufrunden: 10 Bits → 2 Bytes)
constexpr size_t BTN_BYTES = (BTN_COUNT + 7) / 8;
constexpr size_t LED_BYTES = (LED_COUNT + 7) / 8;

// Pin-Zuordnung (gemeinsamer SPI-Bus)
constexpr int PIN_SCK      = D8;   // SPI-Takt (shared)
constexpr int PIN_BTN_PS   = D1;   // CD4021B: Parallel/Serial Select
constexpr int PIN_BTN_MISO = D9;   // CD4021B: Daten (Q8)
constexpr int PIN_LED_MOSI = D10;  // 74HC595: Daten (SER)
constexpr int PIN_LED_RCK  = D0;   // 74HC595: Latch (RCLK)
constexpr int PIN_LED_OE   = D2;   // 74HC595: Output Enable (PWM)

// Timing
constexpr uint32_t IO_PERIOD_MS = 5;   // 200 Hz Abtastrate
constexpr uint32_t DEBOUNCE_MS = 30;   // Entprellzeit

// SPI-Einstellungen
constexpr uint32_t SPI_HZ_BTN = 500000UL;  // 500 kHz (CD4021B)
constexpr uint32_t SPI_HZ_LED = 1000000UL; // 1 MHz (74HC595)
constexpr uint8_t SPI_MODE_BTN = SPI_MODE1; // CPOL=0, CPHA=1
constexpr uint8_t SPI_MODE_LED = SPI_MODE0; // CPOL=0, CPHA=0
```

### bitops.h – Bit-Adressierung

Abstrahiert die Hardware-Verdrahtung der Schieberegister:

```cpp
// ============================================================================
// CD4021B Button Bit-Mapping
// ============================================================================
// Hardware-Verdrahtung: BTN 1 → PI-8 (Pin 1), BTN 8 → PI-1 (Pin 7)
// CD4021B gibt PI-8 zuerst aus, PI-1 zuletzt
// Resultat im empfangenen Byte (MSB-first):
//   - BTN 1 (PI-8) erscheint als Bit 7
//   - BTN 8 (PI-1) erscheint als Bit 0
//
// Formel: btn_bit(id) = 7 - ((id - 1) % 8)
//   btn_bit(1) = 7  ← BTN 1 → Bit 7
//   btn_bit(8) = 0  ← BTN 8 → Bit 0

static inline uint8_t btn_byte(uint8_t id) { return (id - 1) / 8; }
static inline uint8_t btn_bit(uint8_t id)  { return 7 - ((id - 1) % 8); }

// ============================================================================
// 74HC595 LED Bit-Mapping
// ============================================================================
// Hardware-Verdrahtung: LED 1 → QA (Bit 0), LED 8 → QH (Bit 7)
// Gesendet wird MSB-first: Bit 7 zuerst, es rutscht bis QH durch
//
// Formel: led_bit(id) = (id - 1) % 8
//   led_bit(1) = 0  ← LED 1 → Bit 0
//   led_bit(8) = 7  ← LED 8 → Bit 7

static inline uint8_t led_byte(uint8_t id) { return (id - 1) / 8; }
static inline uint8_t led_bit(uint8_t id)  { return (id - 1) % 8; }

// ============================================================================
// Active-Low Hilfsfunktionen (Taster: 0 = gedrückt, Pull-up!)
// ============================================================================
static inline bool is_button_pressed(const uint8_t* arr, uint8_t id) {
    return !((arr[btn_byte(id)] >> btn_bit(id)) & 1);
}

static inline void set_button_pressed(uint8_t* arr, uint8_t id, bool pressed) {
    uint8_t mask = 1 << btn_bit(id);
    if (pressed) arr[btn_byte(id)] &= ~mask;  // 0 = gedrückt
    else         arr[btn_byte(id)] |= mask;   // 1 = losgelassen
}

// ============================================================================
// LED-Hilfsfunktionen
// ============================================================================
static inline bool is_led_on(const uint8_t* arr, uint8_t id) {
    return (arr[led_byte(id)] >> led_bit(id)) & 1;
}

static inline void led_set(uint8_t* arr, uint8_t id, bool on) {
    uint8_t mask = 1 << led_bit(id);
    if (on) arr[led_byte(id)] |= mask;
    else    arr[led_byte(id)] &= ~mask;
}
```

### types.h – Gemeinsame Datentypen

```cpp
struct LogEvent {
    uint32_t timestamp_ms;      // Zeit seit Start in ms
    uint8_t raw[BTN_BYTES];     // Rohzustand der Taster
    uint8_t deb[BTN_BYTES];     // Entprellter Zustand
    uint8_t led[LED_BYTES];     // LED-Ausgabezustand
    uint8_t active_id;          // Aktive Auswahl (0 = keine, sonst 1 bis BTN_COUNT)
    bool raw_changed;           // Flag: Raw hat sich geändert
    bool deb_changed;           // Flag: Debounced hat sich geändert
    bool active_changed;        // Flag: Auswahl hat sich geändert
};
```

### spi_bus.h – HAL-Schicht

```cpp
class SpiBus {
public:
    void begin(int sck, int miso, int mosi);
    void lock();    // Mutex nehmen
    void unlock();  // Mutex freigeben
private:
    SemaphoreHandle_t mtx_;
};

// RAII Guard für automatisches Cleanup
class SpiGuard {
public:
    SpiGuard(SpiBus& bus, const SPISettings& settings);
    ~SpiGuard();  // Automatisch: endTransaction() + unlock()
};
```

### cd4021.h – Taster-Treiber

```cpp
class Cd4021 {
public:
    void init();
    void read_raw(SpiBus& bus, uint8_t* out);  // Liest alle Taster
private:
    SPISettings spi_settings_{SPI_HZ_BTN, MSBFIRST, SPI_MODE_BTN};
};
```

**First-Bit-Problem:** Nach Parallel-Load (P/S HIGH→LOW) liegt das erste Bit (PI-8, Taster 1) bereits an Q8 an – bevor der erste Clock kommt! Die Lösung:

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

### hc595.h – LED-Treiber

```cpp
class Hc595 {
public:
    void init();
    void set_brightness(uint8_t percent);  // PWM via OE
    void write(SpiBus& bus, uint8_t* state);
private:
    void mask_unused(uint8_t* state);  // Ghost-LEDs verhindern
    void latch();  // Shift → Output Register
    SPISettings spi_settings_{SPI_HZ_LED, MSBFIRST, SPI_MODE_LED};
};
```

### debounce.h – Entprellung

```cpp
class Debouncer {
public:
    void init();
    bool update(uint32_t now_ms, const uint8_t* raw, uint8_t* deb);
private:
    uint8_t raw_prev_[BTN_BYTES];
    uint32_t last_change_ms_[BTN_COUNT];  // Timer pro Taster
};
```

Der Algorithmus ist zeitbasiert:

1. Bei Rohwert-Änderung: Timer zurücksetzen
2. Wenn Timer ≥ 30 ms UND Rohwert ≠ entprellt: übernehmen

### selection.h – Auswahl-Logik

```cpp
class Selection {
public:
    void init();
    bool update(const uint8_t* deb_now, uint8_t& active_id);
private:
    uint8_t deb_prev_[BTN_BYTES];
};
```

Prinzip: "Last Press Wins" – der zuletzt gedrückte Taster wird aktiv. Mit `LATCH_SELECTION=true` bleibt die Auswahl nach Loslassen bestehen, bis `LEDCLR` eintrifft oder ein anderer Taster gedrückt wird.

### io_task.h – I/O-Zyklus

```cpp
void start_io_task(QueueHandle_t log_queue);
```

Der Task läuft mit 200 Hz und führt pro Zyklus aus:

1. LED-Befehle aus der Queue übernehmen
2. Taster lesen (CD4021B)
3. Entprellen
4. Auswahl aktualisieren
5. LED-Zustand schreiben (74HC595)
6. Bei Änderung: LogEvent in Queue senden

### serial_task.h – Protokoll-Handler

```cpp
enum LedCommand : uint8_t {
    LED_CMD_SET,    // One-hot
    LED_CMD_ON,     // Additiv ein
    LED_CMD_OFF,    // Additiv aus
    LED_CMD_CLEAR,  // Alle aus
    LED_CMD_ALL     // Alle an
};

typedef void (*LedControlCallback)(LedCommand cmd, uint8_t id);

void start_serial_task(QueueHandle_t log_queue);
void set_led_callback(LedControlCallback callback);
```

## FreeRTOS-Konfiguration

| Task | Core | Priorität | Periode | Funktion |
|------|------|-----------|---------|----------|
| io_task | 1 | 5 | 5 ms | Hardware-I/O |
| serial_task | 1 | 2 | Event-driven | Protokoll |

Core 0 bleibt für WiFi/BLE reserviert (falls später benötigt).

## Datenfluss im Detail

```cpp
// io_task.cpp – Hauptschleife (vereinfacht)
for (;;) {
    vTaskDelayUntil(&last_wake_ticks, pdMS_TO_TICKS(IO_PERIOD_MS));

    // 0. LEDSET, LEDON, LEDOFF, LEDCLR, LEDALL vom Pi übernehmen
    process_led_commands();

    // 1. Taster einlesen
    s_buttons.read_raw(s_spi_bus, s_btn_raw);

    // 2. Entprellen
    const uint32_t now_ms = millis();
    const bool deb_changed = s_debouncer.update(now_ms, s_btn_raw, s_btn_debounced);

    // 3. Auswahl aktualisieren
    const bool active_changed = s_selection.update(s_btn_debounced, s_active_id);

    // 4. Neuer Taster: nur seine LED an. Danach in jedem Zyklus schreiben
    if (active_changed && s_active_id > 0) build_one_hot_led(s_active_id);
    s_leds.write(s_spi_bus, s_led_state);

    // 5. Bei Änderung: Snapshot senden, bei voller Queue verwerfen
    if (deb_changed || active_changed) xQueueSend(s_log_queue, &event, 0);
}
```

## Design-Entscheidungen

### Warum Queue statt direktem Serial-Aufruf?

Die Queue entkoppelt I/O von Serial-Ausgabe:

- io_task blockiert nie (5 ms Deadline)
- serial_task kann langsam sein (USB-Puffer voll)
- Atomare Snapshots (keine Race-Conditions)

### Warum SpiGuard (RAII)?

Garantiert korrektes Cleanup auch bei frühem Return:

```cpp
{
    SpiGuard g(bus, settings);
    if (error) return;  // endTransaction() + unlock() trotzdem!
    SPI.transfer(data);
}
```

### Warum zeitbasiertes Debouncing?

- Unabhängig von Abtastrate
- Jeder Taster hat eigenen Timer
- Schnelle Tastenfolgen möglich

### Warum LED_REFRESH_EVERY_CYCLE?

Beim CD4021B-Read werden Nullen durch den 74HC595 getaktet (gemeinsamer SCK). Ein glitchender Latch-Pin könnte LEDs kurz ausschalten. Der Refresh nach jedem Zyklus kompensiert dies.

## Erweiterung: 100 Buttons

Die Architektur skaliert durch Änderung zweier Konstanten:

```cpp
constexpr uint8_t BTN_COUNT = 100;
constexpr uint8_t LED_COUNT = 100;
// BTN_BYTES und LED_BYTES werden automatisch auf 13 berechnet
```

Alle Schleifen und Bit-Arrays passen sich automatisch an. Die SPI-Transferzeit steigt von ~40 µs auf ~320 µs – weit unter dem 5 ms Budget.

## Build und Upload

```bash
# PlatformIO
cd firmware
pio run -t upload
pio device monitor

# Serial-Ausgabe
# READY
# FW selection-panel v2.5.1
# PRESS 001
```

## Debugging

### Log-Level aktivieren

In `config.h`:

```cpp
constexpr bool LOG_VERBOSE_PER_ID = true;   // Details pro Taster
constexpr bool LOG_ON_RAW_CHANGE = true;    // Rohwert-Änderungen
constexpr bool SERIAL_PROTOCOL_ONLY = false; // Debug-Ausgabe erlauben
```

### Bit-Mapping verifizieren

Im Debug-Modus (`SERIAL_PROTOCOL_ONLY = false`) gibt die Firmware bei jeder Änderung die Bit-Arrays aus. Taster 1 liegt auf IC0 Bit 7 (MSB, active-low), LED 1 auf IC0 Bit 0:

```bash
pio device monitor

# Ausgabe beim Drücken von Taster 1:
# >>> PRESS 001
# ---
# BTN RAW:    IC0: 01111111 (0x7F) | IC1: ...
# BTN DEB:    IC0: 01111111 (0x7F) | IC1: ...
# Active LED (One-Hot): 1
# LED STATE:  IC0: 00000001 (0x01) | IC1: 00000000 (0x00)
# Pressed: 1
```
