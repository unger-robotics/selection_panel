"""Leitet alle Dateien aus Selection-Panel.FCStd ab, unabhängige Schritte gleichzeitig.

    python3 bauen.py stand         zeigt, welche Dateien veraltet sind
    python3 bauen.py               leitet alles neu ab
    python3 bauen.py fem           nur Lochstreifen, Einflussfelder und Netzstudie
    python3 bauen.py modell        FEM-Ergebnis und Blätter in der FCStd, PDF, STEP, netze.json
    python3 bauen.py film          .blend und Film (Blender)
    python3 bauen.py simulation    HTML-Datei
    python3 bauen.py neu           legt eine neue FCStd aus panel_modell.py an, wenn keine da ist

Reihenfolge der Abhängigkeiten: FCStd -> fem -> modell -> film und simulation.
Mit „--ziel ORDNER“ arbeitet alles an der FCStd in einem anderen Ordner, z. B. an einer Kopie.
Die FCStd vorher in FreeCAD speichern und schließen.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

QUELLEN = Path(__file__).resolve().parent
ZIEL = QUELLEN.parent
if "--ziel" in sys.argv:
    stelle = sys.argv.index("--ziel")
    ZIEL = Path(sys.argv[stelle + 1]).resolve()
    del sys.argv[stelle:stelle + 2]
FC = Path(os.environ.get("FREECAD_BIN", "/Applications/FreeCAD.app/Contents/Resources/bin"))
BLENDER = os.environ.get("BLENDER_BIN", "/Applications/Blender.app/Contents/MacOS/Blender")
MODELL = "Selection-Panel.FCStd"
KERNE = os.cpu_count() or 4


# ------------------------------------------------------------------ Hilfen
def lauf(befehl, **umgebung):
    """Startet ein Programm ohne Tastatureingabe und bricht mit dessen Ausgabe ab, wenn es scheitert."""
    with tempfile.TemporaryDirectory() as profil:                        # eigenes FreeCAD-Profil, deine Einstellungen bleiben unberührt
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "FREECAD_USER_HOME": profil, "PANEL": str(ZIEL), **{k: str(v) for k, v in umgebung.items()}}
        p = subprocess.run([str(b) for b in befehl], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, timeout=900)
    aus = "\n".join(z for z in p.stdout.splitlines() if z.strip() and not z.startswith(("This plugin", "No valid GL", "QOpenGL", "(qt.qpa", "OCCT(trace)")))
    if p.returncode:
        raise SystemExit(f"Fehler in {' '.join(map(str, befehl))}\n{aus[-3000:]}")
    return aus


def fem_auftraege(auftraege, arbeit, gleichzeitig=7):
    """Rechnet mehrere FEM-Aufträge gleichzeitig. auftraege = {Name: Auftragstext}. Liefert {Name: Ergebnis}."""
    def einer(paar):
        name, text = paar
        ziel = Path(arbeit) / f"{name}.json"
        lauf([FC / "freecadcmd", QUELLEN / "panel_fem.py"], AUFTRAG=text, ZIEL=ziel, ARBEIT=Path(arbeit) / name, OMP_NUM_THREADS=max(1, KERNE // gleichzeitig))
        return name, json.loads(ziel.read_text(encoding="utf-8"))
    with ThreadPoolExecutor(gleichzeitig) as pool:
        return dict(pool.map(einer, auftraege.items()))


def schreibe(name, daten, einzug=2):
    """Speichert die Daten als JSON im Zielordner."""
    datei = ZIEL / name
    datei.parent.mkdir(exist_ok=True)
    datei.write_text(json.dumps(daten, ensure_ascii=False, indent=einzug) + "\n", encoding="utf-8")


def stand_eintragen(dateien):
    """Hält je Datei die Modellkennung und die Prüfsumme fest."""
    pfad = ZIEL / "stand.json"
    stand = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}
    for name, (art, kennung) in dateien.items():
        stand[name] = {"haengt_an": art, "kennung": kennung, "sha256": hashlib.sha256((ZIEL / name).read_bytes()).hexdigest()[:16]}
    pfad.write_text(json.dumps(stand, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ Schritte
def neu():
    """Erzeugt ein neues FreeCAD-Modell, sofern noch keines vorliegt."""
    if (ZIEL / MODELL).exists():
        raise SystemExit(f"{MODELL} gibt es schon. Maße dort in der Tabelle „Masse“ ändern, zum Neuanlegen die Datei erst umbenennen.")
    for ordner in ("FEM", "Quellen", "Blender", "Simulation"):
        (ZIEL / ordner).mkdir(parents=True, exist_ok=True)
    zeichnung("neu")


def zeichnung(schritt):
    """Startet den Zeichnungsschritt mit der unsichtbaren FreeCAD-Oberfläche."""
    # Die Zeichnung braucht die Oberfläche von FreeCAD; sie läuft unsichtbar ohne Fenster.
    with tempfile.TemporaryDirectory() as t:
        print(lauf([FC / "freecad", QUELLEN / "panel_zeichnung.py"], QT_QPA_PLATFORM="offscreen", SCHRITT=schritt, PROTOKOLL=Path(t) / "protokoll")[-300:])


def fem():
    """Berechnet Lochstreifen, Netzstudie und Einflussfelder für alle zehn Taster."""
    with tempfile.TemporaryDirectory() as arbeit:
        s = fem_auftraege({"voll": "lochstreifen voll", "gelocht": "lochstreifen gelocht"}, arbeit)
        v, g = s["voll"], s["gelocht"]
        ks = g["kennung"]["lochstreifen"]
        schreibe("FEM/Lochstreifen.json", {
            "kennung": ks, "e_faktor": round(v["durchbiegung_mm"] / g["durchbiegung_mm"], 4), "spannungsfaktor_lochrand": round(g["spannung_zu_nennwert"], 3),
            "abweichung_voll_zu_balkentheorie": round(v["durchbiegung_mm"] / v["balkentheorie_voll_mm"] - 1, 4), "masse": g["masse"], "voll": v, "gelocht": g})
        netze = ("2", "3", "4.5")
        r = fem_auftraege({**{f"netz{n}": f"netz {n}" for n in netze}, **{f"t{n}": f"einfluss {n}" for n in range(1, 11)}}, arbeit)     # längster Auftrag zuerst
    faelle = {}
    for fall in ("fest", "drehbar"):
        faelle[fall] = [{"taster": n, "je_N": {"taster_mm": round(k["durchbiegung_taster_mm"] / k["kraft_N"], 6), "vonMises_MPa": round(k["vonMises_ungestoert_MPa"] / k["kraft_N"], 4),
                                               "lager": {e: round(f / k["kraft_N"], 4) for e, f in k["lagerkraft_N"].items()}}, "feld_mm": k["feld_mm_je_N"]}
                        for n in range(1, 11) for k in [r[f"t{n}"][fall]]]
    ke = r["t1"]["kennung"]["einfluss"]
    schreibe("FEM/Einflussfelder.json", {"kennung": ke, "hinweis": "Durchbiegung in mm je 1 N auf dem Taster; Zeilen y von vorn nach hinten, Spalten x von links nach rechts",
                                         "gitter": [41, 26], "faelle": faelle}, None)
    schreibe("FEM/Netzstudie.json", [r[f"netz{n}"][fall] for fall in ("fest", "drehbar") for n in netze])
    stand_eintragen({"FEM/Lochstreifen.json": ("lochstreifen", ks), "FEM/Einflussfelder.json": ("einfluss", ke), "FEM/Netzstudie.json": ("fem", r["netz3"]["kennung"]["fem"])})


def modell():
    """Aktualisiert FEM, Zeichnung und Geometrieexporte aus der FCStd-Datei."""
    zeichnung("ableiten")


def anzeige_kennung():
    """Liest die Modellkennung aus den exportierten Dreiecksnetzen."""
    return json.loads((ZIEL / "Quellen" / "netze.json").read_text(encoding="utf-8"))["kennung"]


def film():
    """Erzeugt die Blender-Szene und den Film für den aktuellen Modellstand."""
    (ZIEL / "Blender").mkdir(exist_ok=True)
    lauf([BLENDER, "--background", "--factory-startup", "--python-exit-code", "1", "--python", QUELLEN.parent / "Blender" / "panel_animation.py", "--", "film"])
    return {f"Blender/Selection-Panel{e}": ("anzeige", anzeige_kennung()) for e in (".blend", "-Film.mp4")}


def simulation():
    """Erzeugt die eigenständige HTML-Datei für den aktuellen Modellstand."""
    (ZIEL / "Simulation").mkdir(exist_ok=True)
    lauf([sys.executable, QUELLEN / "panel_simulation.py"])
    return {"Simulation/Selection-Panel-Simulation.html": ("anzeige", anzeige_kennung())}


def stand():
    """Zeigt die Ergebnisse des Vergleichs mit dem FreeCAD-Modell an."""
    print(lauf([FC / "freecadcmd", QUELLEN / "panel_stand.py"]).partition("---\n")[2])


SCHRITTE = {"neu": neu, "stand": stand, "fem": fem, "modell": modell, "film": film, "simulation": simulation}

if __name__ == "__main__":
    wahl = sys.argv[1:] or ["fem", "modell", "film", "simulation"]
    if unbekannt := [w for w in wahl if w not in SCHRITTE]:
        raise SystemExit(f"Unbekannt: {unbekannt}\n{__doc__}")
    for name in [n for n in ("neu", "fem", "modell") if n in wahl]:
        t = time.time()
        SCHRITTE[name]()
        print(f"{name}: {time.time() - t:.0f} s", flush=True)
    rest = [n for n in ("film", "simulation") if n in wahl]
    with ThreadPoolExecutor(2) as pool:
        for name, (dateien, t) in zip(rest, pool.map(lambda n: (lambda t0: (SCHRITTE[n](), time.time() - t0))(time.time()), rest)):
            stand_eintragen(dateien)
            print(f"{name}: {t:.0f} s", flush=True)
    if "stand" in wahl:
        stand()
