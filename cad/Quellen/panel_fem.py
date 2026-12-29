"""Rechnet die Platine unter der Druckkraft auf einen Taster, mit gmsh und CalculiX aus FreeCAD.

Zwei Lagerungen begrenzen die Wirklichkeit von beiden Seiten:
  fest      Platte unter Kopf und Mutter voll eingespannt      kleinste Durchbiegung
  drehbar   Klemmstelle starr, kann aber kippen, weil die      größte Durchbiegung
            Schraubenfüße lose auf dem Tisch stehen

Das Netz enthält die 2414 Rasterlöcher nicht. Dafür gilt der E-Modul e_modul * e_faktor; den Faktor
liefert der gelochte Biegestreifen (lochstreifen).

Aufruf ohne Fenster:  freecadcmd panel_fem.py  mit der Umgebungsvariablen AUFTRAG:
  lochstreifen voll | lochstreifen gelocht | einfluss <Taster> | netz <mm>     Ausgabe nach ZIEL (JSON)
"""
import json
import os
import shutil
import sys

import FreeCAD as App
import ObjectsFem
import Part

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import panel_modell as pm  # noqa: E402

V = App.Vector
RING, LOT = 0.3, 0.5                                  # Höhe der Klemmringe und Lötstellen im FEM-Körper, mm
NU, RHO = 0.3, 1350                                   # Querdehnzahl üblich; Dichte Mitte aus 1,3 bis 1,4 g/cm³
FAELLE = {"fest": "eingespannt", "drehbar": "Füße lose"}
GITTER = (41, 26)                                     # Stützstellen der Einflussfelder in x und y


# ------------------------------------------------------------------ Körper für die FEM
def koerper(doc):
    """Platte ohne Raster, dazu Klemmringe unter Kopf und Mutter und die vier Lötstellen des belasteten Tasters."""
    b = pm.Bau(doc, "G09_FEM_Koerper", "09 FEM-Körper")
    zu = "hoehe - dicke"
    teile = [doc.Platine_roh]
    for n, sp, ze in pm.ECKEN:
        x, y = pm.ort(sp, ze)
        teile.append(b.zylinder(f"Ring_oben_{n}", "kopf_d", f"{RING} mm", x, y, "hoehe"))
        teile.append(b.zylinder(f"Ring_unten_{n}", "mutter_sw", f"{RING} mm", x, y, f"{zu} - {RING} mm"))
    for i, (sx, sy) in enumerate(((-1, -1.5), (1, -1.5), (-1, 1.5), (1, 1.5))):
        x, y = pm.ort(f"teilung * last_taster + {sx}", f"<<Lage>>.T01_ze + {sy}")
        teile.append(b.quader(f"Loetstelle_{i}", "1.8 mm", "1.8 mm", f"{LOT} mm", x, y, f"{zu} - {LOT} mm"))    # eckig: runde Flächen verlieren im Netz etwa 1 % der Last
    k = b.schnitt("Platine_FEM", b.vereinigung("FEM_voll", teile), doc.Bohrer)
    doc.recompute()
    if len(k.Shape.Solids) != 1 or not k.Shape.isValid():
        raise ValueError("FEM-Körper ist nicht zusammenhängend")
    return k


def flaechen(doc):
    """Sucht Klemm- und Lastflächen über ihre Lage, nicht über ihre Nummer."""
    f, zo, zu = doc.Platine_FEM.Shape.Faces, pm.mass(doc, "hoehe"), pm.mass(doc, "hoehe") - pm.mass(doc, "dicke")
    ebenen = {"oben": zo + RING, "unten": zu - RING, "last": zu - LOT}
    aus = {"last": []}
    for i, fl in enumerate(f, 1):
        c = fl.CenterOfMass
        for art, z in ebenen.items():
            if fl.Surface.TypeId == "Part::GeomPlane" and abs(fl.BoundBox.ZLength) < 1e-6 and abs(c.z - z) < 1e-6:
                if art == "last":
                    aus["last"].append(f"Face{i}")
                else:
                    ecke = ("V" if c.y < pm.mass(doc, "breite") / 2 else "H") + ("L" if c.x < pm.mass(doc, "laenge") / 2 else "R")
                    aus.setdefault(ecke, []).append(f"Face{i}")
    if sorted(map(len, aus.values())) != [2, 2, 2, 2, 4]:
        raise ValueError(f"Klemm- oder Lastflächen unvollständig: {aus}")
    return aus


# ------------------------------------------------------------------ Analysen
def bezuege(doc, fall):
    """Setzt Klemm- und Lastflächen. Nach einer Maßänderung können sich die Flächennummern verschoben haben."""
    k, fl = doc.Platine_FEM, flaechen(doc)
    for ecke in ("VL", "VR", "HL", "HR"):
        doc.getObject(("Einspannung_" if fall == "fest" else "Gelenk_") + ecke).References = [(k, tuple(fl[ecke]))]
    last = doc.getObject(f"Last_{fall}")
    last.References, last.Direction = [(k, tuple(fl["last"]))], (k, [fl["last"][0]])
    doc.recompute()
    if last.DirectionVector.z > 0:                                      # Vorzeichen hängt an der Flächenorientierung
        last.Reversed = not last.Reversed
        doc.recompute()


def analyse(doc, fall):
    """Legt die FEM-Analyse für eine Lagerung und eine Tasterlast an."""
    k, fl = doc.Platine_FEM, flaechen(doc)
    an = ObjectsFem.makeAnalysis(doc, f"FEM_{fall}")
    an.Label = f"FEM · {FAELLE[fall]}"
    w = ObjectsFem.makeMaterialSolid(doc, f"Werkstoff_{fall}")
    w.Label = "Werkstoff · Hartpapier gelocht (Ersatzwert)"
    teile = [w]
    for ecke in ("VL", "VR", "HL", "HR"):
        ref = [(k, tuple(fl[ecke]))]
        if fall == "fest":
            c = ObjectsFem.makeConstraintFixed(doc, f"Einspannung_{ecke}")
            c.Label = f"Einspannung Schraube {ecke}"
        else:
            c = ObjectsFem.makeConstraintRigidBody(doc, f"Gelenk_{ecke}")
            c.Label = f"Gelenk Schraube {ecke}"
            for achse in "XYZ":
                setattr(c, f"TranslationalMode{achse}", "Constraint")
            sp, ze = next((s, z) for n, s, z in pm.ECKEN if n == ecke)
            x, y = pm.ort(sp, ze)
            pm.setz(c, **{"ReferenceNode.x": x, "ReferenceNode.y": y, "ReferenceNode.z": "hoehe - dicke / 2"})
        c.References = ref
        teile.append(c)
    last = ObjectsFem.makeConstraintForce(doc, f"Last_{fall}")
    last.Label = "Druckkraft auf den Taster"
    last.References = [(k, tuple(fl["last"]))]
    last.Direction, last.Reversed = (k, [fl["last"][0]]), True          # Flächennormale zeigt nach unten
    pm.setz(last, Force="kraft")
    netz = ObjectsFem.makeMeshGmsh(doc, f"Netz_{fall}")
    netz.Shape, netz.ElementOrder = k, "2nd"
    netz.HighOrderOptimize = "Optimization"                              # sonst entarten gekrümmte Elemente an den Löchern
    pm.setz(netz, CharacteristicLengthMax="netz")
    lo = ObjectsFem.makeSolverCalculiXCcxTools(doc, f"CalculiX_{fall}")
    lo.AnalysisType, lo.GeometricalNonlinearity, lo.SplitInputWriter = "static", False, False
    for o in [lo, *teile, last, netz]:
        an.addObject(o)
    return an


def werkstoff(doc, fall):
    """Leitet die Materialdaten aus dem E-Modul und dem Lochstreifenfaktor ab."""
    e = pm.mass(doc, "e_modul") * pm.mass(doc, "e_faktor")
    doc.getObject(f"Werkstoff_{fall}").Material = {"Name": "Hartpapier PF CP 201, gelocht", "YoungsModulus": f"{e:.1f} MPa", "PoissonRatio": str(NU),
                                                    "Density": f"{RHO} kg/m^3"}


# ------------------------------------------------------------------ Rechnen
def programm(name):
    """Sucht das benötigte Programm in der FreeCAD-Installation und im Suchpfad."""
    orte = [os.path.join(App.getHomePath(), "bin"), os.path.dirname(sys.executable), os.path.join(sys.prefix, "bin")]
    return next((p for p in (os.path.join(o, name) for o in orte) if os.path.isfile(p)), None) or shutil.which(name)


def rechne(doc, an, ordner):
    """Vernetzt, rechnet und legt das Ergebnis in die Analyse. Liefert Ergebnisobjekt, Netz und Pfad der .dat-Datei."""
    from femmesh.gmshtools import GmshTools
    from femtools import ccxtools
    einst = App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/")
    # bauen.py parallelisiert die Lastfälle. Ein Thread je Gmsh-Lauf hält das
    # Netz am Lochrand reproduzierbar, auch bei der 2-mm-Testplatte.
    einst.GetGroup("Gmsh").SetInt("NumOfThreads", 1)
    for gruppe, name in (("Gmsh", "gmsh"), ("Ccx", "ccx")):
        if not einst.GetGroup(gruppe).GetString(name + "BinaryPath"):
            einst.GetGroup(gruppe).SetBool("UseStandard" + name.capitalize() + "Location", False)
            einst.GetGroup(gruppe).SetString(name + "BinaryPath", programm(name))
    netz = next(o for o in an.Group if o.isDerivedFrom("Fem::FemMeshObject"))
    loeser = next(o for o in an.Group if o.isDerivedFrom("Fem::FemSolverObjectPython"))
    fehler = GmshTools(netz).create_mesh()
    if netz.FemMesh.VolumeCount == 0:
        raise RuntimeError(f"Kein Netz: {fehler}")
    os.makedirs(ordner, exist_ok=True)
    f = ccxtools.FemToolsCcx(an, loeser)
    f.purge_results()
    f.update_objects()
    f.setup_working_dir(ordner)
    f.setup_ccx()
    meldung = f.check_prerequisites()
    if meldung:
        raise RuntimeError(meldung)
    f.write_inp_file()
    gelenke = [o.Name for o in an.Group if o.Name.startswith("Gelenk_")]
    if gelenke:                                                          # Lagerkräfte der Bezugsknoten mit ausgeben
        text = open(f.inp_file_name, encoding="utf-8").read()
        zusatz = "".join(f"*NODE PRINT, NSET={g}_RefNode, TOTALS=ONLY\nRF\n" for g in gelenke)
        open(f.inp_file_name, "w", encoding="utf-8").write(text.replace("*END STEP", zusatz + "*END STEP"))
    status = f.ccx_run()
    if status == 201 and "nonpositive jacobian" in f.ccx_stdout.lower() and not netz.OptimizeNetgen:
        # Bei entarteten Elementen das Netz einmal mit Netgen nachoptimieren.
        # Geometrie, Last und Soll-Netzweite bleiben dabei unverändert.
        netz.OptimizeNetgen = True
        return rechne(doc, an, ordner)
    if status:
        raise RuntimeError(f"CalculiX ist mit Code {status} abgebrochen, siehe {ordner}")
    f.load_results()
    loeser.WorkingDir = ""                                               # sonst steht der Pfad dieses Rechners in der Datei
    for o in list(doc.Objects):
        if o.TypeId == "Fem::FemPostPipeline":                           # doppelte Ablage derselben Felder
            doc.removeObject(o.Name)
    erg = next(o for o in an.Group if o.isDerivedFrom("Fem::FemResultObject"))
    return erg, netz.FemMesh, os.path.splitext(f.inp_file_name)[0] + ".dat"


def auflager(datei):
    """Lagerkräfte je Schraube (fz in N, positiv = Schraube drückt nach oben), Reihenfolge wie im Satznamen."""
    aus, zeilen = {}, open(datei, encoding="ascii", errors="replace").read().splitlines()
    for i, z in enumerate(zeilen):
        if "total force" in z:
            satz = z.split("for set")[1].split()[0]
            ecke = next((e for e in ("VL", "VR", "HL", "HR") if f"_{e}" in satz.upper()), satz)
            aus[ecke] = float(zeilen[i + 2].split()[2])
    return aus


def feld(doc, erg):
    """Durchbiegung w (mm, nach unten positiv) an den Stützstellen, abgelesen auf der Plattenoberseite."""
    import numpy as np
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    n = erg.Mesh.FemMesh.Nodes
    zo = pm.mass(doc, "hoehe")
    p = np.array([(n[i].x, n[i].y, -u.z) for i, u in zip(erg.NodeNumbers, erg.DisplacementVectors) if abs(n[i].z - zo) < 1e-4])
    gx, gy = np.meshgrid(np.linspace(0, pm.mass(doc, "laenge"), GITTER[0]), np.linspace(0, pm.mass(doc, "breite"), GITTER[1]))
    w = LinearNDInterpolator(p[:, :2], p[:, 2])(gx, gy)
    luecken = np.isnan(w)
    w[luecken] = NearestNDInterpolator(p[:, :2], p[:, 2])(gx[luecken], gy[luecken])
    return w


def kennwerte(doc, fall, erg, netz, dat):
    """Bestimmt Durchbiegung, Vergleichsspannung und Lagerkräfte aus dem Ergebnis."""
    import numpy as np
    knoten = erg.Mesh.FemMesh.Nodes
    u = dict(zip(erg.NodeNumbers, erg.DisplacementVectors))
    vm = dict(zip(erg.NodeNumbers, erg.vonMises))
    lastknoten = {i for name in flaechen(doc)["last"] for i in netz.getNodesByFace(doc.Platine_FEM.Shape.getElement(name))}
    schrauben = [(doc.getObject(f"Schraube_{n}").Placement.Base.x, doc.getObject(f"Schraube_{n}").Placement.Base.y) for n, _, _ in pm.ECKEN]
    lot = [(o.Shape.CenterOfMass.x, o.Shape.CenterOfMass.y) for o in (doc.getObject(f"Loetstelle_{i}") for i in range(4))]

    def frei(p):                                                         # Abstand zu Klemm- und Lötstellen mindestens eine Plattendicke
        t = pm.mass(doc, "dicke")
        return all(np.hypot(p.x - x, p.y - y) > pm.mass(doc, "kopf_d") / 2 + t for x, y in schrauben) and all(np.hypot(p.x - x, p.y - y) > 1 + t for x, y in lot)

    ungestoert = max((s for i, s in vm.items() if frei(knoten[i])), default=0)
    spitze = max(vm, key=vm.get)
    r = auflager(dat)
    return {
        "lagerung": FAELLE[fall], "taster": int(pm.mass(doc, "last_taster")), "kraft_N": pm.mass(doc, "kraft"), "dicke_mm": pm.mass(doc, "dicke"),
        "e_ersatz_MPa": round(pm.mass(doc, "e_modul") * pm.mass(doc, "e_faktor"), 1), "netz_mm": pm.mass(doc, "netz"), "knoten": netz.NodeCount, "elemente": netz.VolumeCount,
        "durchbiegung_taster_mm": round(-sum(u[i].z for i in lastknoten) / len(lastknoten), 5), "durchbiegung_max_mm": round(max(-v.z for v in u.values()), 5),
        "vonMises_ungestoert_MPa": round(ungestoert, 3), "vonMises_spitze_MPa": round(vm[spitze], 3), "spitze_ort_mm": [round(c, 1) for c in knoten[spitze]],
        "lagerkraft_N": {k: round(v, 4) for k, v in r.items()}, "lagersumme_N": round(sum(r.values()), 4),
    }


def alles(doc, ordner, faelle=("fest", "drehbar")):
    """Rechnet beide Lagerungen am offenen Dokument. Fehlt die FEM noch, wird sie angelegt."""
    if not doc.getObject("Platine_FEM"):
        koerper(doc)
    aus = {}
    for fall in faelle:
        an = doc.getObject(f"FEM_{fall}") or analyse(doc, fall)
        bezuege(doc, fall)
        werkstoff(doc, fall)
        doc.getObject(f"Netz_{fall}").HighOrderOptimize = "Optimization"
        erg, netz, dat = rechne(doc, an, os.path.join(ordner, fall))
        erg.Label = f"Ergebnis · {FAELLE[fall]}"
        erg.Mesh.Label = f"Ergebnisnetz · {FAELLE[fall]}"
        if not hasattr(an, "Kennung"):
            an.addProperty("App::PropertyString", "Kennung", "Panel", "Prüfsumme der Maße, mit denen dieses Ergebnis gerechnet ist")
        an.Kennung = pm.kennung(doc, "ergebnisnetz")
        aus[fall] = (kennwerte(doc, fall, erg, netz, dat), feld(doc, erg))
    return aus


# ------------------------------------------------------------------ Lochstreifen
def lochstreifen(masse, art, ordner, feinheit=0.8):
    """Kragstreifen aus der Platine, 14 × 3 Raster, Endlast 1 N. Vergleich gelocht / voll gibt den Ersatz-E-Modul."""
    import math
    r, d, t = masse["raster"], masse["loch"], masse["dicke"]
    nx, ny, kraft = 14, 3, 1.0
    laenge, breite = nx * r, ny * r
    doc = App.newDocument("Streifen")
    aussen = Part.makePolygon([V(0, 0), V(laenge, 0), V(laenge, breite), V(0, breite), V(0, 0)])
    kreise = [Part.Wire(Part.makeCircle(d / 2, V((i + .5) * r, (j + .5) * r))) for i in range(nx) for j in range(ny)] if art == "gelocht" else []
    k = doc.addObject("Part::Feature", "Streifen")
    k.Shape = Part.makeFace([aussen, *kreise], "Part::FaceMakerBullseye").extrude(V(0, 0, t))
    ende = {n: next(f"Face{i}" for i, f in enumerate(k.Shape.Faces, 1) if f.BoundBox.XLength < 1e-6 and abs(f.CenterOfMass.x - x) < 1e-6) for n, x in (("ein", 0), ("last", laenge))}
    an = ObjectsFem.makeAnalysis(doc, "FEM_streifen")
    w = ObjectsFem.makeMaterialSolid(doc, "Werkstoff")
    w.Material = {"Name": "Hartpapier", "YoungsModulus": f"{masse['e_modul']} MPa", "PoissonRatio": str(NU), "Density": f"{RHO} kg/m^3"}
    c = ObjectsFem.makeConstraintFixed(doc, "Einspannung")
    c.References = [(k, ende["ein"])]
    last = ObjectsFem.makeConstraintForce(doc, "Last")
    last.References, last.Force = [(k, ende["last"])], f"{kraft} N"
    kante = next(f"Edge{i}" for i, e in enumerate(k.Shape.Edges, 1) if e.BoundBox.ZLength > t * .9 and e.BoundBox.XLength < 1e-6 and e.BoundBox.YLength < 1e-6)
    last.Direction = (k, [kante])
    netz = ObjectsFem.makeMeshGmsh(doc, "Netz")
    netz.Shape, netz.ElementOrder = k, "2nd"
    netz.HighOrderOptimize = "Optimization"
    netz.CharacteristicLengthMax = f"{feinheit} mm"
    lo = ObjectsFem.makeSolverCalculiXCcxTools(doc, "CalculiX")
    lo.AnalysisType, lo.GeometricalNonlinearity, lo.SplitInputWriter = "static", False, False
    for o in (lo, w, c, last, netz):
        an.addObject(o)
    doc.recompute()
    erg, m, _ = rechne(doc, an, ordner)
    n = erg.Mesh.FemMesh.Nodes
    u = dict(zip(erg.NodeNumbers, erg.DisplacementVectors))
    ends = [i for i in u if abs(n[i].x - laenge) < 1e-6]
    w_end = abs(sum(u[i].z for i in ends) / len(ends))
    # Biegespannung im mittleren Drittel, bezogen auf die Nennspannung des vollen Streifens an derselben Stelle
    ueber = max(s / (kraft * (laenge - n[i].x) * 6 / (breite * t * t)) for i, s in zip(erg.NodeNumbers, erg.vonMises) if laenge / 3 < n[i].x < 2 * laenge / 3)
    return {"art": art, "laenge_mm": laenge, "breite_mm": breite, "knoten": m.NodeCount, "elemente": m.VolumeCount, "durchbiegung_mm": w_end,
            "balkentheorie_voll_mm": kraft * laenge ** 3 / (3 * masse["e_modul"] * breite * t ** 3 / 12), "spannung_zu_nennwert": ueber,
            "lochanteil": math.pi * d * d / 4 / r ** 2, "masse": {k: masse[k] for k in ("raster", "loch", "dicke")}}


# ------------------------------------------------------------------ Aufruf ohne Fenster
def auftrag(text, ziel, arbeit):
    """Führt einen Rechenauftrag aus und schreibt die Ergebnisse als JSON."""
    art, *rest = text.split()
    doc = pm.oeffne(os.environ["PANEL"])                                 # wird nicht gespeichert
    if art == "lochstreifen":
        aus = lochstreifen({k: pm.mass(doc, k) for k in ("raster", "loch", "dicke", "e_modul")}, rest[0], arbeit, *map(float, rest[1:]))
    else:
        pm.e_faktor_eintragen(doc, os.path.join(os.environ["PANEL"], "FEM"))
        pm.setze(doc, {"last_taster": rest[0]} if art == "einfluss" else {"netz": f"{rest[0]} mm"})
        roh = alles(doc, arbeit)
        aus = {f: {**k, **({"feld_mm_je_N": (w / k["kraft_N"]).round(6).tolist()} if art == "einfluss" else {})} for f, (k, w) in roh.items()}
    aus["kennung"] = {k: pm.kennung(doc, k) for k in ("lochstreifen", "einfluss", "fem")}
    with open(ziel, "w", encoding="utf-8") as f:
        json.dump(aus, f, ensure_ascii=False)


if os.environ.get("AUFTRAG"):
    import traceback
    fehler = 0
    try:
        auftrag(os.environ["AUFTRAG"], os.environ["ZIEL"], os.environ["ARBEIT"])
    except Exception:
        traceback.print_exc()
        fehler = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(fehler)                                                     # sonst wartet freecadcmd auf Eingaben
