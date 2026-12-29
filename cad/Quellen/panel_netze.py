"""Schreibt die Geometrie des Modells als netze.json für Blender und Three.js und führt stand.json.

Jede Vorlage steht einmal als Dreiecksnetz in der Datei, jede Verknüpfung nur mit Lage und Farbe.
Es kommt nichts hinzu: Auch Tisch, Kraftpfeil, Schaltweg und Tasterlagen stehen im FreeCAD-Modell.
"""
import hashlib
import json
import os

import MeshPart
import Part

import panel_modell as pm

def netz(form, winkel=0.32):
    """Dreiecksnetz; winkel ist die größte Richtungsänderung je Segment in rad (0,32 = 20 Ecken je Kreis)."""
    m = MeshPart.meshFromShape(Shape=form, LinearDeflection=0.05, AngularDeflection=winkel, Relative=False)
    p, f = m.Topology
    return {"p": [round(c, 3) for v in p for c in (v.x, v.y, v.z)], "i": [i for d in f for i in d]}


def daten(doc):
    """Sammelt Dreiecksnetze, Bauteillagen und Modellparameter für die Darstellung."""
    vorlagen, orte = {}, []
    for o in pm.teile(doc):
        if o.TypeId != "App::Link":
            continue
        q = o.LinkedObject
        if q.Name not in vorlagen:
            vorlagen[q.Name] = netz(q.Shape)
        b = o.Placement.Base
        orte.append({"name": o.Name, "gruppe": next(g for g in pm.SICHTBAR if o in doc.getObject(g).Group)[4:], "netz": q.Name, "farbe": o.Farbe, "ort": [round(c, 4) for c in b]})
    vorlagen["Platine"] = netz(doc.Platine.Shape, 0.2)
    orte.insert(0, {"name": "Platine", "gruppe": "Platine", "netz": "Platine", "farbe": "hartpapier", "ort": [0, 0, 0]})
    loch = Part.makeCylinder(doc.Rasterloch_1.Radius.Value, doc.Rasterloch_1.Height.Value)
    vorlagen["Rasterloch"] = netz(loch, 0.53)                                 # 12 Ecken je Loch
    z = doc.Rasterloch_1.Placement.Base.z
    loecher = [[round(s.CenterOfMass.x, 4), round(s.CenterOfMass.y, 4)] for s in doc.Lochraster.Shape.Solids]
    taster = [{"nr": n, "x": round(doc.getObject(f"T{n:02d}_Stoessel").Placement.Base.x, 4), "y": round(doc.getObject(f"T{n:02d}_Stoessel").Placement.Base.y, 4),
               "stoessel_z": round(Part.getShape(doc.getObject(f"T{n:02d}_Stoessel")).BoundBox.ZMax, 4)} for n in range(1, 11)]
    return {"kennung": pm.kennung(doc, "anzeige"), "kennung_einfluss": pm.kennung(doc, "einfluss"), "einheit": "mm, x nach rechts, y nach hinten, z nach oben, Tisch bei z = 0",
            "masse": {z[0]: round(pm.mass(doc, z[0]), 6) for z in pm.MASSE}, "farben": pm.FARBEN, "netze": vorlagen, "teile": orte,
            "raster": {"netz": "Rasterloch", "z": round(z, 4), "orte": loecher}, "taster": taster,
            "schrauben": {n: [round(c, 4) for c in doc.getObject(f"Schraube_{n}").Placement.Base] for n, _, _ in pm.ECKEN}}


def schreibe(doc, datei):
    """Exportiert die Geometrie in Ruhestellung und liefert die Zahl der Dreiecke."""
    if doc.Stellung.aktiv != 0 or doc.Stellung.druck != 0:
        raise ValueError("Tabelle „Stellung“ muss auf 0 stehen, sonst sitzt ein Stößel in den Netzen zu tief")
    d = daten(doc)
    with open(datei, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    return sum(len(d["netze"][t["netz"]]["i"]) // 3 for t in d["teile"]) + len(d["raster"]["orte"]) * len(d["netze"]["Rasterloch"]["i"]) // 3


# ------------------------------------------------------------------ Stand der abgeleiteten Dateien
def pruefsumme(datei):
    """Liefert die ersten 16 Hexadezimalstellen der SHA-256-Prüfsumme."""
    with open(datei, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def stand_eintragen(ziel, doc, dateien, inhalte=None):
    """Merkt je abgeleiteter Datei, mit welchen Maßen sie entstanden ist. inhalte schreibt JSON-Dateien gleich mit."""
    for name, inhalt in (inhalte or {}).items():
        with open(os.path.join(ziel, name), "w", encoding="utf-8") as f:
            json.dump(inhalt, f, ensure_ascii=False, indent=2)
            f.write("\n")
    pfad = os.path.join(ziel, "stand.json")
    stand = json.load(open(pfad, encoding="utf-8")) if os.path.exists(pfad) else {}
    for name, art in dateien.items():
        stand[name] = {"haengt_an": art, "kennung": pm.kennung(doc, art), "sha256": pruefsumme(os.path.join(ziel, name))}
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(stand, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
