/**
 * @file cd4021.h
 * @brief CD4021B Treiber (Parallel-In/Serial-Out Schieberegister)
 *
 * Liest Taster über Hardware-SPI ein.
 *
 * Besonderheit "First-Bit-Problem":
 * Nach Parallel-Load liegt Q8 sofort an, BEVOR der erste Clock kommt.
 * SPI samplet aber erst NACH der ersten Flanke -> Bit 1 geht verloren.
 * Lösung: Erstes Bit vor SPI per digitalRead() sichern.
 */
#ifndef CD4021_H
#define CD4021_H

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
 * @brief Treiber für CD4021B Schieberegister (Taster-Input)
 */
class Cd4021 {
public:
    /**
     * @brief Initialisiert GPIO-Pins
     */
    void init();

    /**
     * @brief Liest alle Taster (mit First-Bit-Korrektur)
     * @param bus SPI-Bus Instanz
     * @param[out] out Rohzustand [BTN_BYTES], active-low (0 = gedrückt)
     */
    void read_raw(SpiBus& bus, uint8_t* out);

private:
    SPISettings spi_settings_{SPI_HZ_BTN, MSBFIRST, SPI_MODE_BTN};  /**< SPI-Einstellungen */
};

#endif // CD4021_H
