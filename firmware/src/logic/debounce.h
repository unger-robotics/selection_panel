/**
 * @file debounce.h
 * @brief Zeitbasiertes Debouncing für Taster
 *
 * Warum zeitbasiert statt Counter-basiert?
 * - Unabhängig von Abtastrate (IO_PERIOD_MS kann variieren)
 * - Jeder Taster hat eigenen Timer (schnelle Tastenfolgen möglich)
 * - Einfach zu verstehen und debuggen
 *
 * Algorithmus:
 * 1. Bei jeder Rohwert-Änderung: Timer zurücksetzen
 * 2. Wenn Timer abgelaufen UND Rohwert != Debounced: Übernehmen
 */
#ifndef DEBOUNCE_H
#define DEBOUNCE_H

// =============================================================================
// INCLUDES
// =============================================================================

#include "bitops.h"
#include "config.h"
#include <Arduino.h>

// =============================================================================
// CLASSES
// =============================================================================

/**
 * @brief Zeitbasierter Entpreller für Taster
 */
class Debouncer {
public:
    /**
     * @brief Konstruktor - initialisiert Member auf sichere Werte
     */
    Debouncer() : raw_prev_{}, last_change_ms_{} {}

    /**
     * @brief Initialisiert interne Zustände für Betrieb
     */
    void init();

    /**
     * @brief Aktualisiert Debounce-Zustand
     * @param[in] now_ms Aktuelle Zeit in ms aus millis(), Überlauf ist zulässig
     * @param[in] raw Aktueller Rohzustand [BTN_BYTES], active-low
     * @param[in,out] deb Entprellter Zustand [BTN_BYTES], active-low
     * @return true wenn sich etwas geändert hat
     */
    bool update(uint32_t now_ms, const uint8_t* raw, uint8_t* deb);

private:
    uint8_t raw_prev_[BTN_BYTES];       /**< Rohzustand vom letzten Zyklus */
    uint32_t last_change_ms_[BTN_COUNT];   /**< Zeitpunkt der letzten Änderung pro Taster */
};

#endif // DEBOUNCE_H
