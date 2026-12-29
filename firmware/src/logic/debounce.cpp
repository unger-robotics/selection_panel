/**
 * @file debounce.cpp
 * @brief Debouncer Implementation
 */

// =============================================================================
// INCLUDES
// =============================================================================

#include "logic/debounce.h"

// =============================================================================
// ÖFFENTLICHE FUNKTIONEN
// =============================================================================

void Debouncer::init() {
    // Alle Taster als "losgelassen" initialisieren (0xFF = Active-Low)
    for (size_t i = 0; i < BTN_BYTES; ++i) {
        raw_prev_[i] = 0xFF;
    }

    // Timer auf 0 = sofortige Übernahme beim ersten echten Tastendruck
    for (size_t i = 0; i < BTN_COUNT; ++i) {
        last_change_ms_[i] = 0;
    }
}

bool Debouncer::update(uint32_t now_ms, const uint8_t *raw, uint8_t *deb) {
    bool any_changed = false;

    for (uint8_t id = 1; id <= BTN_COUNT; ++id) {
        const bool raw_now = is_button_pressed(raw, id);
        const bool raw_prev = is_button_pressed(raw_prev_, id);
        const bool deb_now = is_button_pressed(deb, id);

        // Rohwert geändert? -> Timer zurücksetzen
        // Das ist der "Prellen erkannt"-Moment
        if (raw_now != raw_prev) {
            last_change_ms_[id - 1] = now_ms;
        }

        // Timer abgelaufen UND Zustand unterschiedlich? -> Übernehmen
        // Der Taster war DEBOUNCE_MS lang stabil, also ist es ein echter Druck
        const bool timer_expired = (now_ms - last_change_ms_[id - 1] >= DEBOUNCE_MS);
        const bool states_differ = (raw_now != deb_now);

        if (timer_expired && states_differ) {
            set_button_pressed(deb, id, raw_now);
            any_changed = true;
        }
    }

    // Rohzustand für nächsten Zyklus merken
    for (size_t i = 0; i < BTN_BYTES; ++i) {
        raw_prev_[i] = raw[i];
    }

    return any_changed;
}
