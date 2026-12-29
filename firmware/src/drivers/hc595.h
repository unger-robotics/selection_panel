/**
 * @file hc595.h
 * @brief 74HC595 Treiber (Serial-In/Parallel-Out Schieberegister)
 *
 * Steuert LEDs über Hardware-SPI.
 *
 * Besonderheiten:
 * - Daisy-Chain: Letztes Byte zuerst senden (rutscht durch die Kette)
 * - Ghost-Maskierung: Unbenutzte Bits auf 0 setzen
 * - PWM über OE: Globale Helligkeitsregelung
 */
#ifndef HC595_H
#define HC595_H

// =============================================================================
// INCLUDES
// =============================================================================

#include "config.h"
#include "hal/spi_bus.h"
#include <Arduino.h>

// =============================================================================
// CLASSES
// =============================================================================

/**
 * @brief Treiber für 74HC595 Schieberegister (LED-Output)
 */
class Hc595 {
public:
    /**
     * @brief Initialisiert GPIO-Pins und PWM
     */
    void init();

    /**
     * @brief Setzt globale LED-Helligkeit
     * @param[in] percent Helligkeit in Prozent, 0 = aus, 100 = voll. Der Aufrufer
     *            hält den Bereich ein, größere Werte werden nicht begrenzt.
     */
    void set_brightness(uint8_t percent);

    /**
     * @brief Schreibt LED-Zustand über SPI und latcht
     * @param bus SPI-Bus Instanz
     * @param[in,out] state LED-Zustand [LED_BYTES], ungenutzte Bits werden gelöscht
     */
    void write(SpiBus& bus, uint8_t* state);

private:
    /**
     * @brief Setzt unbenutzte Bits auf 0 (Ghost-LEDs verhindern)
     * @param state LED-Zustand Array
     */
    void mask_unused(uint8_t* state);

    /**
     * @brief Latch-Impuls: Übernimmt Schieberegister -> Ausgänge
     */
    void latch();

    SPISettings spi_settings_{SPI_HZ_LED, MSBFIRST, SPI_MODE_LED};  /**< SPI-Einstellungen */
};

#endif // HC595_H
