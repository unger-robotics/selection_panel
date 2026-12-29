"""Prüft die Abhängigkeiten: ändert ein Testmaß an einer Kopie und leitet dort alles neu ab.

    python3 panel_test.py              Testmaß Plattendicke 1,6 -> 2,0 mm, dazu Einzeländerungen aller wichtigen Maße
    python3 panel_test.py dicke 2.4    anderes Testmaß in mm
    python3 panel_test.py einzeln      nur die Einzeländerungen, etwa 30 s

Das Original wird nur gelesen; am Ende vergleicht das Skript seine Prüfsummen. Ergebnis: ../Test/Pruefbericht.json
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HIER = Path(__file__).resolve().parent
CAD = HIER.parent
MATRIX = [("Masse", "laenge", "170 mm"), ("Masse", "breite", "110 mm"), ("Masse", "dicke", "2 mm"), ("Masse", "hoehe", "40 mm"), ("Masse", "raster", "2.5 mm"), ("Masse", "loch", "1.3 mm"),
          ("Masse", "bohrung", "3.4 mm"), ("Masse", "teilung", "6"), ("Masse", "led_h", "10 mm"), ("Masse", "taster_hub", "0.4 mm"), ("Masse", "kraft", "3 N"), ("Masse", "last_taster", "3"),
          ("Masse", "pfeil_je_n", "15 mm"), ("Masse", "e_modul", "6000"), ("Masse", "netz", "4 mm"), ("Lage", "T01_ze", "6.5")]


# ------------------------------------------------------------------ Teil in FreeCAD
def rundlauf(pm, ziel):
    """Vergleicht das frische mit dem gespeicherten und wieder geöffneten Modell, auch nach Änderungen an Maßen und Stellung."""
    import FreeCAD as App

    def lagen(doc):
        aus = []
        for schritt in ({}, {"Masse": {"laenge": "170 mm", "hoehe": "35 mm", "teilung": "6"}}, {"Stellung": {"aktiv": "9", "druck": "0.5"}}, {"Stellung": {"aktiv": "3", "druck": "1"}}):
            for tabelle, werte in schritt.items():
                pm.setze(doc, werte, tabelle)
            aus.append({o.Name: [round(c, 4) for c in o.Placement.Base] + ([round(o.Shape.Volume, 3)] if o.isDerivedFrom("Part::Feature") else []) for o in doc.Objects if hasattr(o, "Placement") and o.TypeId.startswith(("Part::", "App::Link"))})
        return aus
    doc = pm.baue()
    doc.saveAs(os.path.join(ziel, pm.NAME + ".FCStd"))
    frisch = lagen(doc)
    App.closeDocument(doc.Name)
    wieder = lagen(pm.oeffne(ziel))
    return {"gleich": frisch == wieder, "abweichend": sorted({n for a, b in zip(frisch, wieder) for n in a if a[n] != b.get(n)})}


def in_freecad():
    """Führt die gewählte Modellprüfung innerhalb von FreeCAD aus."""
    sys.path.insert(0, str(HIER))
    sys.dont_write_bytecode = True
    os.environ.pop("PROTOKOLL", None)
    import panel_fem as pf
    import panel_modell as pm
    import panel_zeichnung as pz
    auftrag, ziel = json.loads(os.environ["TEST"]), os.environ["PANEL"]
    if auftrag["art"] == "rundlauf":
        Path(os.environ["ERGEBNIS"]).write_text(json.dumps(rundlauf(pm, ziel)), encoding="utf-8")
        return
    doc = pm.oeffne(ziel)
    pf.koerper(doc) if not doc.getObject("Platine_FEM") else None

    def anders(a, b):                                                    # Hüllmaße gebogener Drähte schwanken mit der Anzeigefeinheit um 0,01 mm
        return a is None or any(abs(x - y) > 0.02 for x, y in zip(a, b))

    def zustand():
        pz.blaetter_rechnen(doc)
        form = {o.Name: (round(o.Shape.Volume, 4), *(round(c, 4) for c in (o.Shape.BoundBox.XMin, o.Shape.BoundBox.YMin, o.Shape.BoundBox.ZMin, o.Shape.BoundBox.XMax, o.Shape.BoundBox.YMax, o.Shape.BoundBox.ZMax)))
                for o in doc.Objects if o.isDerivedFrom("Part::Feature") and not o.Shape.isNull()}
        lage = {o.Name: tuple(round(c, 4) for c in o.Placement.Base) for o in doc.Objects if o.TypeId == "App::Link"}
        return {"koerper": form, "lagen": lage, "zeichnung": pz.massliste(doc), "kennung": {a: pm.kennung(doc, a) for a in pm.KENNUNG}, "loecher": len(doc.Lochraster.Shape.Solids)}

    if auftrag["art"] == "aendern":
        pm.setze(doc, {auftrag["mass"]: f"{auftrag['wert']} mm"})
        pz.speichern(doc, ziel)
        aus = {"zeichnung": zustand()["zeichnung"]}
    else:
        aus, vorher = [], zustand()
        for tabelle, kurz, wert in auftrag["liste"]:
            t = doc.getObject(tabelle)
            zelle = t.getCellFromAlias(kurz)
            alt = t.getContents(zelle)
            zeile = {"mass": kurz, "neu": wert}
            try:
                pm.setze(doc, {kurz: wert}, tabelle)
                n = zustand()
                zeile.update({
                    "koerper": sum(anders(vorher["koerper"].get(k), v) for k, v in n["koerper"].items()), "lagen": sum(vorher["lagen"][k] != v for k, v in n["lagen"].items()), "rasterloecher": n["loecher"],
                    "zeichnung": {k: [vorher["zeichnung"][k], v] for k, v in n["zeichnung"].items() if abs(v - vorher["zeichnung"][k]) > 1e-6},
                    "veraltet": [a for a, k in n["kennung"].items() if k != vorher["kennung"][a]], "fem_koerper_gueltig": bool(doc.Platine_FEM.Shape.isValid() and pf.flaechen(doc))})
            except Exception as e:
                zeile["fehler"] = str(e)
            t.set(zelle, alt)
            doc.recompute()
            aus.append(zeile)
        ende = zustand()
        aus = {"zeilen": aus, "abweichend": [k for k in vorher["koerper"] if anders(vorher["koerper"][k], ende["koerper"][k])] + [k for a in ("lagen", "zeichnung", "kennung") for k in vorher[a] if vorher[a][k] != ende[a][k]]}
    Path(os.environ["ERGEBNIS"]).write_text(json.dumps(aus, ensure_ascii=False), encoding="utf-8")


# ------------------------------------------------------------------ Teil außerhalb
def freecad(ziel, **auftrag):
    """Startet einen Test in FreeCAD und liest dessen JSON-Ergebnis."""
    import bauen
    with tempfile.TemporaryDirectory() as t:
        aus = Path(t) / "aus.json"
        bauen.lauf([bauen.FC / "freecad", HIER / "panel_test.py"], QT_QPA_PLATFORM="offscreen", PANEL=ziel, TEST=json.dumps(auftrag), ERGEBNIS=aus)
        return json.loads(aus.read_text(encoding="utf-8"))


def kette(ziel, *schritte):
    """Führt die gewählten Ableitungsschritte an der Testkopie aus."""
    p = subprocess.run([sys.executable, str(HIER / "bauen.py"), "--ziel", str(ziel), *schritte], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(p.stdout[-1500:] + p.stderr[-1500:])
    return p.stdout


def zustaende(ziel):
    """Liest den Zustand der FEM-Ergebnisse und der abgeleiteten Dateien aus."""
    return {z[19:].split("   ->")[0]: z[:18].strip() for z in kette(ziel, "stand").splitlines() if len(z) > 19 and "stand:" not in z}


def summen(ordner):
    """Ermittelt Prüfsummen der Projektdateien ohne Testkopien und Python-Cache."""
    return {str(p.relative_to(ordner)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ordner.rglob("*")) if p.is_file() and "Test" not in p.relative_to(ordner).parts and "__pycache__" not in p.parts}


def einzeln():
    """Ändert jedes Maß aus MATRIX für sich an einer Kopie und setzt es zurück. Dazu der Rundlauf Speichern und Öffnen."""
    with tempfile.TemporaryDirectory() as t:
        def auftrag(teil):
            ordner = Path(t) / str(teil)
            ordner.mkdir()
            if teil == 3:
                return freecad(ordner, art="rundlauf")
            shutil.copy2(CAD / "Selection-Panel.FCStd", ordner)
            return freecad(ordner, art="matrix", liste=MATRIX[teil::3])
        *teile, rund = ThreadPoolExecutor(4).map(auftrag, range(4))
    zeilen = {z["mass"]: z for x in teile for z in x["zeilen"]}
    return {"einzelaenderungen": [zeilen[k] for _, k, _ in MATRIX], "nach_zuruecksetzen_abweichend": [a for x in teile for a in x["abweichend"]], "rundlauf": rund}


def haupt(mass="dicke", wert="2.0"):
    """Ändert ein Maß an der Testkopie und vergleicht die Stände vor und nach der Neuberechnung."""
    if not mass.isidentifier() or not wert.replace(".", "", 1).isdecimal():
        raise SystemExit("Erwartet werden Maßname und Millimeterwert, z. B. dicke 2.0")
    t0, vorher = time.time(), summen(CAD)
    ziel = CAD / "Test" / f"{mass}-{wert}mm"
    shutil.rmtree(ziel, ignore_errors=True)
    for name in json.loads((CAD / "stand.json").read_text(encoding="utf-8")):
        (ziel / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(CAD / name, ziel / name)
    for name in ("Selection-Panel.FCStd", "stand.json"):
        shutil.copy2(CAD / name, ziel / name)
    b = {"testmass": mass, "wert_mm": float(wert), "stand_vor_aenderung": zustaende(ziel)}
    b["zeichnung_vorher"] = json.loads((ziel / "FEM/Ergebnis.json").read_text(encoding="utf-8"))["masse_zeichnung_mm"]
    fem_vorher = json.loads((ziel / "FEM/Ergebnis.json").read_text(encoding="utf-8"))["faelle"]
    b["zeichnung_sofort"] = freecad(ziel, art="aendern", mass=mass, wert=wert)["zeichnung"]
    b["stand_nach_aenderung"] = zustaende(ziel)
    print(f"Kopie geändert {time.time() - t0:.0f} s", flush=True)
    kette(ziel, "fem", "modell")
    print(f"FEM, Blätter, Netze {time.time() - t0:.0f} s", flush=True)
    with ThreadPoolExecutor(2) as pool:                                  # der Film braucht die Grafik, die Einzeländerungen die Kerne
        rest = pool.submit(kette, ziel, "film", "simulation")
        b.update(einzeln())
        rest.result()
    b["stand_nach_ableitung"] = zustaende(ziel)
    e = json.loads((ziel / "FEM/Ergebnis.json").read_text(encoding="utf-8"))
    b["zeichnung_nachher"] = e["masse_zeichnung_mm"]
    b["fem"] = {f: {"vorher_mm": fem_vorher[f]["durchbiegung_taster_mm"], "nachher_mm": e["faelle"][f]["durchbiegung_taster_mm"], "verhaeltnis": round(e["faelle"][f]["durchbiegung_taster_mm"] / fem_vorher[f]["durchbiegung_taster_mm"], 4),
                    "lagersumme_N": e["faelle"][f]["lagersumme_N"]} for f in fem_vorher}
    lochstreifen = [json.loads((o / "FEM/Lochstreifen.json").read_text(encoding="utf-8"))["e_faktor"] for o in (CAD, ziel)]
    b["e_faktor"] = lochstreifen
    b["original_unveraendert"] = summen(CAD) == vorher
    b["dauer_s"] = round(time.time() - t0)
    (CAD / "Test" / "Pruefbericht.json").write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in b.items() if k not in ("zeichnung_nachher", "zeichnung_vorher")}, ensure_ascii=False, indent=1))


if os.environ.get("TEST"):
    import traceback
    fehler = 0
    try:
        in_freecad()
    except Exception:
        os.write(1, traceback.format_exc().encode())
        fehler = 1
    os._exit(fehler)
elif __name__ == "__main__":
    sys.dont_write_bytecode = True
    if sys.argv[1:] == ["einzeln"]:
        print(json.dumps(einzeln(), ensure_ascii=False, indent=1))
    else:
        haupt(*sys.argv[1:])
