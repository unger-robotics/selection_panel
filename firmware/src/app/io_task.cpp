/**
 * @file io_task.cpp
 * @brief IO Task Implementation
 */

// =============================================================================
// INCLUDES
// =============================================================================

#include "app/io_task.h"

#include "bitops.h"
#include "config.h"
#include "types.h"
#include <Arduino.h>

#include "app/serial_task.h"
#include "drivers/cd4021.h"
#include "drivers/hc595.h"
#include "hal/spi_bus.h"
#include "logic/debounce.h"
#include "logic/selection.h"

// =============================================================================
// TYPES
// =============================================================================

/**
 * @brief LED-Befehl Struktur (für Queue)
 */
struct LedCommandEvent {
    LedCommand cmd; /**< Befehlstyp */
    uint8_t id;     /**< LED-ID (1-basiert) */
};

// =============================================================================
// MODUL-LOKALE VARIABLEN
// =============================================================================

static QueueHandle_t s_log_queue = nullptr;
static QueueHandle_t s_led_cmd_queue = nullptr;

// Hardware-Abstraktionen
static SpiBus s_spi_bus;
static Cd4021 s_buttons;
static Hc595 s_leds;

// Logik-Module
static Debouncer s_debouncer;
static Selection s_selection;

// Zustände
static uint8_t s_btn_raw[BTN_BYTES];
static uint8_t s_btn_raw_prev[BTN_BYTES];
static uint8_t s_btn_debounced[BTN_BYTES];
static uint8_t s_led_state[LED_BYTES];
static uint8_t s_active_id = 0;

// Remote-Modus: Wenn true, steuert der Pi die LEDs
static bool s_is_remote_mode = false;

// =============================================================================
// PRIVATE HILFSFUNKTIONEN
// =============================================================================

/**
 * @brief Vergleicht zwei Arrays
 * @return true wenn identisch
 */
static inline bool arrays_equal(const uint8_t *a, const uint8_t *b, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        if (a[i] != b[i]) {
            return false;
        }
    }
    return true;
}

/**
 * @brief Prüft ob irgendein Taster gedrückt
 */
static inline bool any_pressed(const uint8_t *deb) {
    for (size_t i = 0; i < BTN_BYTES; ++i) {
        if (deb[i] != 0xFF) {
            return true;
        }
    }
    return false;
}

/**
 * @brief Setzt LED-Zustand basierend auf ID (One-Hot: nur eine LED an)
 * @param id LED-ID (0 = alle aus, 1-LED_COUNT = diese LED an)
 */
static void build_one_hot_led(uint8_t id) {
    memset(s_led_state, 0x00, LED_BYTES);
    if (id >= 1 && id <= LED_COUNT) {
        const uint8_t byte_idx = led_byte(id);
        const uint8_t bit_pos = led_bit(id);
        s_led_state[byte_idx] |= (1u << bit_pos);
    }
}

/**
 * @brief Setzt alle LEDs an
 */
static void set_all_leds() {
    memset(s_led_state, 0xFF, LED_BYTES);
    // Ungenutzte Bits maskieren
    if (LED_COUNT % 8 != 0) {
        const uint8_t used_bits = LED_COUNT % 8;
        const uint8_t mask = static_cast<uint8_t>((1u << used_bits) - 1);
        s_led_state[LED_BYTES - 1] &= mask;
    }
}

/**
 * @brief Schaltet einzelne LED ein (additiv)
 */
static void set_led_on(uint8_t id) {
    if (id >= 1 && id <= LED_COUNT) {
        const uint8_t byte_idx = led_byte(id);
        const uint8_t bit_pos = led_bit(id);
        s_led_state[byte_idx] |= (1u << bit_pos);
    }
}

/**
 * @brief Schaltet einzelne LED aus (additiv)
 */
static void set_led_off(uint8_t id) {
    if (id >= 1 && id <= LED_COUNT) {
        const uint8_t byte_idx = led_byte(id);
        const uint8_t bit_pos = led_bit(id);
        s_led_state[byte_idx] &= ~(1u << bit_pos);
    }
}

/**
 * @brief LED-Callback (wird vom Serial-Task aufgerufen)
 */
static void led_control_callback(LedCommand cmd, uint8_t id) {
    if (s_led_cmd_queue == nullptr) {
        return;
    }

    LedCommandEvent event = {cmd, id};
    // Non-blocking: Wenn Queue voll, wird Befehl verworfen
    xQueueSend(s_led_cmd_queue, &event, 0);
}

/**
 * @brief LED-Befehle verarbeiten (aus Queue)
 * @return true wenn LED-Zustand geändert
 */
static bool process_led_commands() {
    LedCommandEvent event;
    bool led_changed = false;

    // Alle wartenden Befehle verarbeiten
    while (xQueueReceive(s_led_cmd_queue, &event, 0) == pdTRUE) {
        switch (event.cmd) {
        case LED_CMD_SET:
            build_one_hot_led(event.id);
            s_active_id = event.id;
            s_is_remote_mode = true;
            led_changed = true;
            break;

        case LED_CMD_ON:
            set_led_on(event.id);
            s_is_remote_mode = true;
            led_changed = true;
            break;

        case LED_CMD_OFF:
            set_led_off(event.id);
            s_is_remote_mode = true;
            led_changed = true;
            break;

        case LED_CMD_CLEAR:
            memset(s_led_state, 0x00, LED_BYTES);
            s_active_id = 0;
            s_is_remote_mode = false; // Lokale Kontrolle wieder aktiv
            led_changed = true;
            break;

        case LED_CMD_ALL:
            set_all_leds();
            s_is_remote_mode = true;
            led_changed = true;
            break;
        }
    }

    return led_changed;
}

// =============================================================================
// TASK-FUNKTION
// =============================================================================

/**
 * @brief Hauptschleife des IO-Tasks
 */
static void io_task_function(void *) {
    // -------------------------------------------------------------------------
    // Initialisierung (einmalig)
    // -------------------------------------------------------------------------
    s_spi_bus.begin(PIN_SCK, PIN_BTN_MISO, PIN_LED_MOSI);

    s_buttons.init();
    s_leds.init();

    s_debouncer.init();
    s_selection.init();

    // LED-Callback registrieren
    set_led_callback(led_control_callback);

    // Alle Taster als "losgelassen" initialisieren
    memset(s_btn_raw, 0xFF, BTN_BYTES);
    memset(s_btn_raw_prev, 0xFF, BTN_BYTES);
    memset(s_btn_debounced, 0xFF, BTN_BYTES);
    memset(s_led_state, 0x00, LED_BYTES);

    s_active_id = 0;
    build_one_hot_led(s_active_id);
    s_leds.write(s_spi_bus, s_led_state);

    // Für präzises Timing: Startzeit merken
    TickType_t last_wake_ticks = xTaskGetTickCount();

    // -------------------------------------------------------------------------
    // Hauptschleife (endlos)
    // -------------------------------------------------------------------------
    for (;;) {
        // Warten bis nächste Periode (kompensiert Ausführungszeit)
        vTaskDelayUntil(&last_wake_ticks, pdMS_TO_TICKS(IO_PERIOD_MS));

        // ---------------------------------------------------------------------
        // 0. LED-Befehle vom Pi verarbeiten
        // ---------------------------------------------------------------------
        bool led_cmd_processed = process_led_commands();

        // ---------------------------------------------------------------------
        // 1. Taster einlesen
        // ---------------------------------------------------------------------
        s_buttons.read_raw(s_spi_bus, s_btn_raw);
        const bool raw_changed = !arrays_equal(s_btn_raw, s_btn_raw_prev, BTN_BYTES);

        // ---------------------------------------------------------------------
        // 2. Entprellen
        // ---------------------------------------------------------------------
        const uint32_t now_ms = millis();
        const bool deb_changed = s_debouncer.update(now_ms, s_btn_raw, s_btn_debounced);

        // ---------------------------------------------------------------------
        // 3. Auswahl aktualisieren
        // ---------------------------------------------------------------------
        const bool active_changed = s_selection.update(s_btn_debounced, s_active_id);

        // ---------------------------------------------------------------------
        // 4. LEDs aktualisieren
        // ---------------------------------------------------------------------
        // Lokaler Tastendruck beendet Remote-Modus und übernimmt Kontrolle
        if (active_changed && s_active_id > 0) {
            s_is_remote_mode = false;
            build_one_hot_led(s_active_id);
        }
        // Ohne Remote-Modus: LEDs folgen lokaler Auswahl
        else if (active_changed && !s_is_remote_mode) {
            build_one_hot_led(s_active_id);
        }

        // LED-Hardware aktualisieren
        if (LED_REFRESH_EVERY_CYCLE || led_cmd_processed || active_changed) {
            s_leds.write(s_spi_bus, s_led_state);
        }

        // ---------------------------------------------------------------------
        // 5. Log-Event erstellen und senden
        // ---------------------------------------------------------------------
        const bool should_log = deb_changed || active_changed || (LOG_ON_RAW_CHANGE && raw_changed);

        const bool not_empty = any_pressed(s_btn_debounced) || active_changed;

        if (should_log && not_empty && s_log_queue != nullptr) {
            LogEvent event = {};
            event.timestamp_ms = now_ms;
            memcpy(event.raw, s_btn_raw, BTN_BYTES);
            memcpy(event.deb, s_btn_debounced, BTN_BYTES);
            memcpy(event.led, s_led_state, LED_BYTES);
            event.active_id = s_active_id;
            event.raw_changed = raw_changed;
            event.deb_changed = deb_changed;
            event.active_changed = active_changed;

            // Nicht-blockierend: Bei voller Queue wird Event verworfen
            xQueueSend(s_log_queue, &event, 0);
        }

        // Raw-Zustand für nächsten Zyklus merken
        memcpy(s_btn_raw_prev, s_btn_raw, BTN_BYTES);
    }
}

// =============================================================================
// ÖFFENTLICHE FUNKTIONEN
// =============================================================================

void start_io_task(QueueHandle_t log_queue) {
    s_log_queue = log_queue;

    // LED-Befehls-Queue erstellen
    s_led_cmd_queue = xQueueCreate(8, sizeof(LedCommandEvent));

    xTaskCreatePinnedToCore(io_task_function, "IO", 8192, nullptr, PRIO_IO, nullptr, CORE_APP);
}
