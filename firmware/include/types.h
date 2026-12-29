/**
 * @file types.h
 * @brief Gemeinsame Datentypen für das Selection Panel
 *
 * Definiert strukturierte Typen für die Kommunikation zwischen Tasks.
 */
#ifndef TYPES_H
#define TYPES_H

// =============================================================================
// INCLUDES
// =============================================================================

#include "config.h"
#include <Arduino.h>

// =============================================================================
// TYPES
// =============================================================================

/**
 * @brief Snapshot des Systemzustands für die Queue zwischen IO und Serial.
 *
 * Ein Queue-Element = ein atomarer Snapshot.
 * Keine Race-Conditions zwischen Feldern.
 */
struct LogEvent {
    uint32_t timestamp_ms;  /**< Zeit seit Start in ms, aus millis() */
    uint8_t raw[BTN_BYTES]; /**< Rohzustand der Taster */
    uint8_t deb[BTN_BYTES]; /**< Entprellter Zustand */
    uint8_t led[LED_BYTES]; /**< LED-Ausgabezustand */
    uint8_t active_id;      /**< Aktive Auswahl (0 = keine, sonst 1 bis BTN_COUNT) */
    bool raw_changed;       /**< Flag: Raw hat sich geändert */
    bool deb_changed;       /**< Flag: Debounced hat sich geändert */
    bool active_changed;    /**< Flag: Auswahl hat sich geändert */
};

#endif // TYPES_H
