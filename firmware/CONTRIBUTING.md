# Contributing

## Build & Test

```bash
pio run                    # Kompilieren
pio run -t upload          # Flashen
pio device monitor         # Serial-Monitor
./tools/format.sh          # Code formatieren
./tools/lint.sh            # Statische Analyse
./tools/naming.sh          # Bezeichner prüfen (clang-tidy)
```

## Dogma

- Kein dynamischer Speicher im Dauerbetrieb
- Kein Serial im IO-Pfad
- Keine blockierenden Delays im Taskpfad (`vTaskDelayUntil`)
- Hardware-Zugriff nur ueber HAL/Driver-Schichten

## Coding-Standards

### Naming Conventions

| Element | Stil | Beispiel |
|---------|------|----------|
| Dateien | snake_case | `spi_bus.cpp` |
| Typen (Struct, Enum, Alias) | PascalCase | `LogEvent`, `LedCommand` |
| Funktionen | snake_case | `start_io_task` |
| Klassen | PascalCase | `SpiBus` |
| Private Member | `_` Suffix | `mtx_`, `raw_prev_` |
| Modul-lokale Variablen (`static`) | `s_` Präfix | `s_log_queue` |
| Größen mit Einheit | Einheit am Ende | `now_ms`, `SPI_HZ_BTN` |
| Konstanten | UPPER_SNAKE_CASE | `BTN_COUNT` |

### Kommentare (BARR-C/Doxygen)

```cpp
/**
 * @file dateiname.cpp
 * @brief Kurzbeschreibung
 */

/**
 * @brief Funktionsbeschreibung
 * @param name Beschreibung
 * @return Beschreibung
 */
```

### Sektionen in Dateien

```cpp
// INCLUDES
// TYPES
// MODUL-LOKALE VARIABLEN
// PRIVATE HILFSFUNKTIONEN
// OEFFENTLICHE FUNKTIONEN
// PRIVATE METHODEN
```

## Code Style

- Mapping/Bitlogik zentral in `bitops.h` (kein Copy&Paste)
- Kommentare erklaeren **warum** (Timing, Edge-Cases, Hardware)
- Hardware-Details nur in `drivers/`
- Logik (Debounce/Selection) ohne Pins/SPI
- Keine Magic Numbers - nutze `config.h`
- Keine impliziten Casts - `stdint.h` Typen bevorzugen
- ISR kurz halten: Event -> Queue, Arbeit in Task

## Vor dem Commit

1. `./tools/format.sh` - Code formatieren
2. `pio run` - Kompiliert ohne Fehler
3. `./tools/lint.sh` - Keine HIGH/MEDIUM Warnungen
4. `./tools/naming.sh` - Bezeichner nach `docs/konventionen`
5. Testen auf Hardware (falls moeglich)

## Pull Requests

- Jede Aenderung hat: (1) Grund, (2) DoD-Test, (3) Doku-Update falls Mapping/Policy betroffen
- Commit-Messages: Imperativ, kurz, aussagekraeftig
- Eine Aenderung pro Commit
