/**
 * @file config.h
 * @brief Pins, Zeiten und Größen der Firmware an einer Stelle.
 */
#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>
#include <SPI.h>

// =============================================================================
// HARDWARE-KONFIGURATION: Selection Panel (Modulare Architektur)
// =============================================================================
//
// Schichtenmodell:
//   main.cpp          → Entry Point, Queue-Erstellung
//   app/              → FreeRTOS Tasks (io_task, serial_task)
//   logic/            → Geschäftslogik (debounce, selection)
//   drivers/          → Hardware-Treiber (cd4021, hc595)
//   hal/              → Hardware Abstraction (spi_bus)
//
// =============================================================================

// -----------------------------------------------------------------------------
// Anzahl der Ein-/Ausgänge
// -----------------------------------------------------------------------------
/** Anzahl der Taster, 1 bis 100. IDs laufen von 1 bis BTN_COUNT. */
constexpr uint8_t BTN_COUNT = 10;
/** Anzahl der LEDs, 1 bis 100. IDs laufen von 1 bis LED_COUNT. */
constexpr uint8_t LED_COUNT = 10;

/** Länge der Taster-Bitfelder in Byte, aufgerundet (10 Bit → 2 Byte). */
constexpr size_t BTN_BYTES = (BTN_COUNT + 7) / 8;
/** Länge der LED-Bitfelder in Byte, aufgerundet (10 Bit → 2 Byte). */
constexpr size_t LED_BYTES = (LED_COUNT + 7) / 8;

// -----------------------------------------------------------------------------
// Pin-Zuordnung (XIAO ESP32-S3)
// -----------------------------------------------------------------------------
// Gemeinsamer SPI-Bus für CD4021B und 74HC595
/** SPI-Takt für beide Ketten. */
constexpr int PIN_SCK = D8;
/** CD4021B Parallel/Serial Select, HIGH lädt parallel. */
constexpr int PIN_BTN_PS = D1;
/** CD4021B Daten (Q8). */
constexpr int PIN_BTN_MISO = D9;
/** 74HC595 Daten (SER). */
constexpr int PIN_LED_MOSI = D10;
/** 74HC595 Latch (STCP), übernimmt bei steigender Flanke. */
constexpr int PIN_LED_RCK = D0;
/** 74HC595 Output Enable, active-low, per PWM angesteuert. */
constexpr int PIN_LED_OE = D2;

// -----------------------------------------------------------------------------
// Timing
// -----------------------------------------------------------------------------
/** Sollperiode des IO-Tasks in ms (5 ms = 200 Hz), muss kürzer als DEBOUNCE_MS sein. */
constexpr uint32_t IO_PERIOD_MS = 5;

/** Zeit in ms, die ein Taster stabil sein muss. Der Wechsel gilt ab genau DEBOUNCE_MS. */
constexpr uint32_t DEBOUNCE_MS = 30;

// -----------------------------------------------------------------------------
// Selection-Verhalten
// -----------------------------------------------------------------------------
/** true: Auswahl bleibt nach dem Loslassen. false: Sie erlischt, sobald kein Taster gedrückt ist.
 */
constexpr bool LATCH_SELECTION = true;

// -----------------------------------------------------------------------------
// SPI-Einstellungen
// -----------------------------------------------------------------------------
/** SPI-Takt in Hz beim Lesen der CD4021B, gewählt für den Steckbrett-Aufbau. */
constexpr uint32_t SPI_HZ_BTN = 500000UL;
/** SPI-Takt in Hz beim Schreiben der 74HC595. */
constexpr uint32_t SPI_HZ_LED = 1000000UL;

/** CD4021B schiebt bei steigender Flanke, Abtastung bei fallender (MODE1). */
constexpr uint8_t SPI_MODE_BTN = SPI_MODE1;
/** 74HC595 übernimmt bei steigender Flanke (MODE0). */
constexpr uint8_t SPI_MODE_LED = SPI_MODE0;

// -----------------------------------------------------------------------------
// PWM für LED-Helligkeit
// -----------------------------------------------------------------------------
// OE ist active-low: 0% Duty = volle Helligkeit, 100% = aus
// Code invertiert automatisch.
/** true: Helligkeit per PWM an OE. false: OE dauerhaft aktiv. */
constexpr bool USE_OE_PWM = true;
/** LED-Helligkeit beim Start in Prozent, 0 = aus, 100 = voll. */
constexpr uint8_t PWM_DUTY_PERCENT = 50;
/** PWM-Frequenz in Hz, 1 kHz wirkt flimmerfrei. */
constexpr uint32_t PWM_FREQ_HZ = 1000;
/** LEDC-Kanal für PIN_LED_OE. */
constexpr uint8_t LEDC_CHANNEL = 0;
/** PWM-Auflösung in Bit (8 Bit = 256 Stufen). */
constexpr uint8_t LEDC_RESOLUTION = 8;

// -----------------------------------------------------------------------------
// Serial-Protokoll (Phase 7: Raspberry Pi Bridge)
// -----------------------------------------------------------------------------
/** Baudrate in Bit/s, muss zu SERIAL_BAUD in server.py passen. */
constexpr uint32_t SERIAL_BAUD = 115200;
/**
 * true: nur Protokollzeilen (READY, FW, PRESS …). false: Debug-Ausgabe.
 * Der Server liest einzelne Zahlen als Tastendruck, Debug-Zeilen können
 * deshalb falsche PRESS-Ereignisse auslösen.
 */
constexpr bool SERIAL_PROTOCOL_ONLY = true;
/** Beim Start READY senden. */
constexpr bool SERIAL_SEND_READY = true;
/** Beim Start die Zeile FW … senden. */
constexpr bool SERIAL_SEND_FW_LINE = true;

// -----------------------------------------------------------------------------
// Debug-Logging
// -----------------------------------------------------------------------------
/** Detaillierte Ausgabe pro Taster und LED, nur ohne SERIAL_PROTOCOL_ONLY. */
constexpr bool LOG_VERBOSE_PER_ID = false;
/** Auch unentprellte Änderungen melden, macht Prellen sichtbar. */
constexpr bool LOG_ON_RAW_CHANGE = false;
/** Plätze der Log-Queue. Bei voller Queue verwirft der IO-Task Ereignisse. */
constexpr uint8_t LOG_QUEUE_LEN = 32; // größer: weniger Drop-Risiko bei Burst-Events

// -----------------------------------------------------------------------------
// FreeRTOS-Konfiguration
// -----------------------------------------------------------------------------
/** CPU-Kern für IO- und Serial-Task. Kern 0 bleibt dem WLAN/BLE-Stack. */
constexpr BaseType_t CORE_APP = 1;

/** Hoch, damit der 200-Hz-Zyklus jitterarm bleibt. */
constexpr UBaseType_t PRIO_IO = 5;
/** Niedriger als PRIO_IO, darf den IO-Task nicht stören. */
constexpr UBaseType_t PRIO_SERIAL = 2;

// -----------------------------------------------------------------------------
// LED-Update Policy
// -----------------------------------------------------------------------------
/**
 * LEDs in jedem Zyklus neu schreiben.
 * Beim Lesen der CD4021B taktet SPI 0x00, der 74HC595 schiebt dabei Nullen in
 * sein Register. Eine Störung an RCK würde sie auf die Ausgänge übernehmen.
 * Der Refresh stellt den Zustand spätestens nach IO_PERIOD_MS wieder her.
 */
constexpr bool LED_REFRESH_EVERY_CYCLE = true;

static_assert(PWM_DUTY_PERCENT <= 100, "PWM_DUTY_PERCENT must be 0..100");
static_assert(BTN_COUNT > 0 && LED_COUNT > 0, "BTN/LED count must be > 0");

#endif // CONFIG_H
