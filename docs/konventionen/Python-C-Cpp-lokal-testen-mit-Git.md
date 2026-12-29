# Python, C und C++ lokal testen und mit Git sichern

Ausgabe 2 · 27. Dezember 2026 · [Lernplan und Testtabelle CAN-01](Fahrzeugtechnik-Robotik-Software-und-Standards.md)

**Leitfrage – Ist die eigene Änderung getestet und landet genau diese Änderung im richtigen Repository?**

Abschnitt 2 prüft die CAN-01-Regeln mit einem unabhängigen Python-Beispiel. In Abschnitt 3 testest du den Kurscode mit dem Makefile im Hauptordner (`Makefile` im Kursverzeichnis). Abschnitt 4 zeigt, wie du die geprüfte Änderung im passenden lokalen Repository sicherst.

## 1. Arbeitsverzeichnis prüfen

Im Hauptordner `Schaffranek` ausführen. Die folgenden Befehle lesen den lokalen Stand.

```bash
pwd
git rev-parse --show-toplevel
git -C Python-Pro rev-parse --show-toplevel
git status --short
git -C Python-Pro status --short
python3 --version
cc --version
c++ --version
make --version
grep -nE '^(include|[[:alnum:]_-]+[[:space:]]*:)' Makefile
```

Die beiden Git-Befehle sollten für getrennte Repositories verschiedene Wurzelverzeichnisse ausgeben. Bei identischen Pfaden zuerst die Ordnerstruktur klären. Die Textsuche zeigt einfache Ziele und Einbindungen. Dynamisch erzeugte Regeln können fehlen. Bei einer Abweichung gilt das lokale Makefile einschließlich eingebundener Dateien.

## 2. Unabhängiger Vergleich für CAN-01

Dieser Block läuft mit Python 3 ohne Zusatzpakete und ohne Kursverzeichnis. Sage zuerst die Ergebnisse für T03 und Z01 voraus. Vergleiche dann deine Vorhersage mit der Ausgabe. Der Fahrwunsch im Beispiel beträgt immer 50 %.

```bash
python3 - <<'PY'
"""Vergleiche die CAN-01-Referenz mit festen Erwartungswerten."""

STOP_DISTANCE_MM = 200
TIMEOUT_MS = 50
REQUEST_PCT = 50


def reference_command_pct(
    has_sample: bool, is_sample_valid: bool, distance_mm: int, sample_age_ms: int
) -> int:
    """Liefere den Sollwert in Prozent für die Übung CAN-01.

    Abstand und Alter sind ganze Zahlen in mm und ms.
    Ein negatives Alter sperrt die Freigabe.
    Ohne Nachricht haben Abstand und Alter keine Bedeutung.
    """
    if not has_sample or not is_sample_valid:
        return 0
    if distance_mm <= STOP_DISTANCE_MM or not 0 <= sample_age_ms < TIMEOUT_MS:
        return 0
    return REQUEST_PCT


# ID, Empfang, Signal gültig, Abstand in mm, Alter in ms, Soll in %
cases = [
    ("T01", False, False, 0, 0, 0),
    ("T02", True, True, 201, 49, 50),
    ("T03", True, True, 200, 10, 0),
    ("T04", True, True, 199, 10, 0),
    ("T05", True, False, 500, 10, 0),
    ("T06", True, True, 500, 50, 0),
    ("T07", True, True, 500, 60, 0),
    ("Z01", True, True, 201, 10, 50),
    ("Z02", True, True, 500, 49, 50),
    ("Z03", False, True, 500, 10, 0),
]

failures = 0
for case_id, *inputs, expected_pct in cases:
    actual_pct = reference_command_pct(*inputs)
    passed = actual_pct == expected_pct
    failures += int(not passed)
    print(case_id, "OK" if passed else "FEHLER", expected_pct, actual_pct)
raise SystemExit(1 if failures else 0)
PY
```

**Erwartung** – Zehn Zeilen mit `OK` und Exitcode 0. Die letzten beiden Zahlen jeder Zeile sind Soll- und Istwert in Prozent. Z01 und Z02 prüfen je eine Grenze isoliert. Z03 simuliert widersprüchliche Eingaben. Auch bei scheinbar plausiblen Restdaten verhindert der fehlende Empfang die Freigabe.

Alle zehn Fälle findest du in den Python-Tests (`Python-Pro/grundlagen/ergaenzung/test_can01.py` im Kursverzeichnis) und in der Testtabelle für C und C++ (`tests/faelle.h` im Kursverzeichnis). Achte bei Z03 darauf, wie die Tests den fehlenden Empfang darstellen. Python übergibt `None` für Abstand und Alter. In C verbindet der Aufrufer Empfang und Gültigkeit zu einem Wahrheitswert. In C++ bleibt der Aufruf von `on_message` aus.

## 3. Kursprojekt mit Make prüfen

Im Hauptordner `Schaffranek` zuerst die einzelne Datei prüfen, dann die CAN-01-Ergebnisse vergleichen und zuletzt die gemeinsamen Prüfungen ausführen.

```bash
make check SRC=Python-Pro/grundlagen/ergaenzung/can01.py &&
make lernen &&
make all
```

`make lernen` führt die Python-Tests für CAN-01 und die zehn gemeinsamen Fälle in C17 und C++17 aus. Vier weitere Python-Tests prüfen einen fehlenden Abstand, ein fehlendes Alter, ein negatives Alter und einen Fahrwunsch von 37 %.

`make all` kombiniert `make check` und `make test`. Dazu gehören fünf Python-Kurse, Beispiele aus Informatik-Einstieg und CAN-01 in C17, C23, C++17 und C++20. Für C und C++ ist die Musterlösung `Solution` voreingestellt. Ohne Fallfilter laufen dabei auch die Tests für Fahrzeugmodelle, Container, Dateisuche und Bildverarbeitung.

### Eigene C- und C++-Lösung

Öffne die Aufgabe für C (`C-Programmierung/grundlagen/05_Functions/Uebungen/Can01MotorRelease/Exercise.md` im Kursverzeichnis) oder C++ (`C++Programmierung/grundlagen/09_Objects/Uebungen/MotorRelease/Exercise.md` im Kursverzeichnis). Führe für deine Lösung den Befehl der jeweiligen Sprache aus.

```bash
make test-c VARIANTE=Exercise
make test-cpp VARIANTE=Exercise
```

Die Ausgabe getrennt für C17, C23, C++17 und C++20 prüfen. Für jeden vorgesehenen Lauf müssen Tests gefunden worden sein und die eigene Variante muss erkennbar sein. Ein erfolgreicher Lauf der Musterlösung sagt nichts über die eigene Implementierung aus. Eine Vorlage, die stets 0 % liefert, besteht sechs der sieben Grundfälle. **T02** deckt diesen Fehler auf.

| Weitere Kursbefehle | Was wird geprüft? |
| --- | --- |
| `make python`, `make c`, `make cpp` | Eine Sprachgruppe prüfen |
| `make konventionen` | Namen, Python-Docstrings und öffentliche Header ausgewählter Lektionen prüfen |
| `make konventionen VARIANTE=Exercise` | Bei C und C++ die Übungsvorlagen auswählen, auch vor der ersten eigenen Lösung |
| `make test FALL=T02` | Testnummer filtern. Bei Machine-Learning und Deep-Learning gehört sie zu ML-01 bzw. DL-01. |
| `make asan` | In den C- und C++-Tests mit ASan und UBSan nach Speicherfehlern und undefiniertem Verhalten suchen |
| `make coverage` | HTML-Berichte unter `build/lokal/coverage/` erzeugen. Das Makefile gibt die Pfade zu den jeweiligen `index.html` aus. |
| `make kurse` | Weitere C- und C++-Kursprogramme bauen |
| `make kursstil` | Reguläre C- und C++-Kursprogramme bauen und ihre Namen sowie den Python-Stil prüfen |
| `make gui` | Die sechs GUI-Musterlösungen ohne Fenster bauen |
| `make tracker` | `kurs-tracker` mit Kursdaten, ESLint und Tests prüfen |
| `make status` | Git-Stand der acht Kurse und des Kurs-Trackers anzeigen. Den Hauptordner mit `git status --short` prüfen. |
| `make clean` | `build/lokal` löschen. Vorher benötigte Berichte sichern und Zielpfad prüfen. |

Eigene pytest-Dateien heißen `test_*.py` und liegen im jeweiligen Testverzeichnis, bei Python-Pro zum Beispiel unter `grundlagen/ergaenzung/`. Die zentralen GoogleTest-Dateien sind test_c.cc (`tests/test_c.cc` im Kursverzeichnis) und test_cpp.cc (`tests/test_cpp.cc` im Kursverzeichnis). Bei einem neuen Fall prüfen, ob der Testlauf ihn tatsächlich auflistet.

## 4. Nur die geprüfte Änderung sichern

Beispiel für eine vollständig geprüfte Datei im eigenständigen Repository Python-Pro. Der Pfad hinter `-C Python-Pro` beginnt innerhalb dieses Kurses.

```bash
git -C Python-Pro status --short
git -C Python-Pro add -- grundlagen/ergaenzung/can01.py &&
git -C Python-Pro diff --cached --check &&
git -C Python-Pro diff --cached
```

Die letzte Ausgabe zeigt **alle** vorgemerkten Änderungen. Nur wenn genau der gewünschte Umfang enthalten ist, den Commit ausführen. Für einzelne Abschnitte einer bereits bekannten Datei eignet sich vor dem Vormerken `git add -p` anstelle des vollständigen Hinzufügens. Tests laufen im Arbeitsverzeichnis und können dadurch auch noch nicht vorgemerkte Änderungen enthalten.

```bash
git -C Python-Pro commit -m "CAN-01: Altersgrenze bei 50 ms prüfen" &&
git -C Python-Pro show --stat -1 &&
git -C Python-Pro status --short
```

`git commit -am` würde weitere Änderungen an bereits verfolgten Dateien einbeziehen und neue, zuvor nicht vorgemerkte Dateien auslassen. Für Änderungen an `Makefile`, `tests/` oder `docs/` im Hauptprojekt den Git-Stand dort separat prüfen. Ein Commit bleibt lokal, bis ein Push erfolgt.

## 5. Fehler eingrenzen

| Meldung oder Beobachtung | Nächster Schritt |
| --- | --- |
| `No rule to make target` | Arbeitsordner, Schreibweise und eingebundene Makefiles prüfen. |
| `File would be reformatted` | `make -C Python-Pro fix` kann mehrere Dateien ändern. Danach Diff prüfen und Tests wiederholen. |
| `code should be clang-formatted` | `clang-format -i DATEI` ändert die angegebene Datei direkt. |
| Compilerfehler bei `-std=c23` | Tatsächlich verwendeten Compiler und unterstützte Optionen prüfen. Einen älteren Entwurfsmodus im Bericht separat kennzeichnen. |
| `FAILED` oder `***Failed` | Variante, Test-ID, Einheit und Vergleichsoperator prüfen. Bei T06 muss bereits 0 % herauskommen. |
| `.venv/bin/python: No such file` | Kursverzeichnis und Interpreter prüfen. Falls vorgesehen, `make -C Python-Pro setup` für diesen Kurs ausführen. |

Für eigene Module gelten die [Namenskonventionen](namenskonventionen_fahrzeugtechnik_robotik.md) und die [Kommentarregeln](kommentar_konventionen_fahrzeugtechnik_robotik.md). Formatierung, Namensprüfung, Funktionstests und Hardwaremessungen beantworten jeweils andere Fragen.

**Quellen** · [Git – Änderungen vormerken und sichern](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository) · [GNU Make – Ziele](https://www.gnu.org/software/make/manual/html_node/Goals.html) · [GCC – C-Sprachversionen](https://gcc.gnu.org/projects/c-status.html)
