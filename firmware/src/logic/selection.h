/**
 * @file selection.h
 * @brief One-Hot Selection Logik
 *
 * Wählt einen Taster aus wenn mehrere gedrückt sind.
 *
 * Verhalten:
 * - "Last press wins": Neuer Tastendruck überschreibt vorherige Auswahl
 * - Flanken-basiert: Reagiert nur auf Übergänge (nicht gedrückt -> gedrückt)
 * - LATCH_SELECTION=true: Auswahl bleibt nach Loslassen bestehen
 * - LATCH_SELECTION=false: Auswahl erlischt wenn nichts gedrückt
 */
#ifndef SELECTION_H
#define SELECTION_H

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
 * @brief One-Hot Auswahllogik für Taster
 */
class Selection {
public:
    /**
     * @brief Konstruktor - initialisiert Member auf sichere Werte
     */
    Selection() : deb_prev_{} {}

    /**
     * @brief Initialisiert interne Zustände für Betrieb
     */
    void init();

    /**
     * @brief Aktualisiert Auswahl basierend auf Flanken
     * @param[in] deb_now Aktueller entprellter Zustand [BTN_BYTES], active-low
     * @param[in,out] active_id Aktuelle Auswahl, 0 = keine, sonst 1 bis BTN_COUNT
     * @return true wenn sich active_id geändert hat
     */
    bool update(const uint8_t* deb_now, uint8_t& active_id);

private:
    uint8_t deb_prev_[BTN_BYTES];  /**< Debounced-Zustand vom letzten Zyklus */
};

#endif // SELECTION_H
