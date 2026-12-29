/**
 * @file main.cpp
 * @brief Selection Panel Entry Point (v2.5.0)
 *
 * Aufbau:
 * - setup() erstellt Queue und startet Tasks
 * - loop() ist leer (Tasks übernehmen die Arbeit)
 *
 * Warum Queue in main.cpp und nicht in einem Task?
 * Queue muss vor beiden Tasks existieren.
 * main.cpp ist der natürliche Ort für "Verbindung" zwischen Modulen.
 *
 * Serial-Initialisierung:
 * Erfolgt in serial_task.cpp (einzige Stelle für Serial I/O).
 * Hier nur delay() für USB-CDC Stabilisierung.
 */

// =============================================================================
// INCLUDES
// =============================================================================

#include "config.h"
#include "types.h"
#include <Arduino.h>

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

#include "app/io_task.h"
#include "app/serial_task.h"

// =============================================================================
// MODUL-LOKALE VARIABLEN
// =============================================================================

static QueueHandle_t s_log_queue = nullptr;

// =============================================================================
// ARDUINO ENTRY POINTS
// =============================================================================

/**
 * @brief Arduino Setup - Erstellt Queue und startet Tasks
 */
void setup() {
    // USB-CDC braucht Zeit zum Initialisieren
    // Serial.begin() erfolgt in serial_task.cpp
    delay(1500);

    // Queue für Log-Events erstellen
    // Größe: LOG_QUEUE_LEN Events, jedes sizeof(LogEvent) Bytes
    s_log_queue = xQueueCreate(LOG_QUEUE_LEN, sizeof(LogEvent));

    // Tasks starten
    // IO hoch: harter 200 Hz Zyklus, soll jitterarm bleiben
    // Serial niedriger: darf drosseln, darf IO nicht stören
    start_io_task(s_log_queue);
    start_serial_task(s_log_queue);
}

/**
 * @brief Arduino Loop - Leer, Tasks übernehmen die Arbeit
 */
void loop() {
    // Tasks übernehmen die Arbeit
    // vTaskDelay(portMAX_DELAY) spart CPU-Zeit
    vTaskDelay(portMAX_DELAY);
}
