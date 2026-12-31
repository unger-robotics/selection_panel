"""Legt zwei Zeichnungsblätter A3 im Modell an und leitet FEM-Ergebnis, PDF, STEP und netze.json ab.

Aufruf über bauen.py: „neu“ legt die FCStd an, „modell“ öffnet sie und erzeugt die Ableitungen.
Alle Maße der Zeichnung hängen an Maßstrecken im Modell. Ändert sich ein Wert in der Tabelle
„Masse“, ändern sich Ansichten und Maßzahlen mit; nur die PDF-Datei ist neu auszugeben.
Projektionsmethode 1 (ISO 5456-2): Draufsicht unter, Ansicht von links rechts neben der Vorderansicht.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui
import TechDraw  # noqa: F401  (meldet die Zeichnungsobjekte an)
import TechDrawGui
from PySide import QtCore

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
sys.dont_write_bytecode = True
import panel_fem as pf  # noqa: E402
import panel_modell as pm  # noqa: E402
import panel_netze as pn  # noqa: E402

V = App.Vector
NUMMER, STAND = "SP-10-ME", "2026-12-29"
VORLAGE = os.path.join(HIER, "Vorlagen", "Panel-A3.svg")
SCHRIFT = "osifont"


def warte(sekunden=0.3, bis=None, laengstens=60):
    """Verarbeitet Ereignisse, bis die Wartezeit abläuft oder die Bedingung erfüllt ist."""
    anfang = time.time()
    while time.time() - anfang < (laengstens if bis else sekunden):
        Gui.updateGui()
        if bis and bis():
            return
        time.sleep(0.02)
    if bis:
        raise RuntimeError("TechDraw wurde nicht fertig")


# ------------------------------------------------------------------ Maßstrecken und Tabellen im Modell
def massstrecken(doc):
    """Legt je Maß eine Strecke mit Ausdrücken an. Das Maß greift an ihr an, deshalb verschieben es neue Kantennummern nicht."""
    b = pm.Bau(doc, "G10_Massstrecken", "10 Maßstrecken der Zeichnung")
    vl, bo = ("0 mm", "0 mm"), {n: pm.ort(sp, ze) for n, sp, ze in pm.ECKEN}

    def lage(n):
        return pm.ort(f"<<Lage>>.{n}_sp", f"<<Lage>>.{n}_ze")

    def strecke(name, a, e, za="hoehe", ze="hoehe"):
        b.neu("Part::Line", "S_" + name, X1=a[0], Y1=a[1], Z1=za, X2=e[0], Y2=e[1], Z2=ze)

    strecke("hoehe", vl, vl, "0 mm")
    strecke("gesamt", ("laenge", "0 mm"), ("laenge", "0 mm"), "0 mm", "hoehe + leiste_h + 2.5 mm + 1.2 mm + 3.2 mm")
    strecke("dicke", vl, vl, "hoehe - dicke")
    strecke("fussabstand_x", bo["VL"], bo["VR"], "0 mm", "0 mm")
    strecke("fussabstand_y", bo["VL"], bo["HL"], "0 mm", "0 mm")
    strecke("teilung", lage("T01"), lage("T02"))
    strecke("taster_rand", vl, lage("T01"))
    strecke("led_taster", lage("T10"), lage("LED10"))
    strecke("laenge", vl, ("laenge", "0 mm"))
    strecke("breite", vl, ("0 mm", "breite"))
    strecke("bohr_x", bo["VL"], bo["VR"])
    strecke("bohr_y", bo["VL"], bo["HL"])
    strecke("bohr_rand_l", vl, bo["VL"])
    strecke("bohr_rand_r", ("laenge", "0 mm"), bo["VR"])
    for name, e in (("raster_x", pm.ort("2", "1")), ("raster_y", pm.ort("1", "2"))):
        strecke(name, pm.ort("1", "1"), e)
    strecke("raster_rand", vl, pm.ort("1", "1"))
    # Eckausschnitt mit echten Rasterlöchern für die Einzelheit X
    kasten = b.neu("Part::Box", "Detail_Kasten", Length="rand_x + 4.5 * raster", Width="rand_y + 4.5 * raster", Height="dicke + 2 mm", z="hoehe - dicke - 1 mm")
    platte = b.neu("Part::Common", "Detail_Platte")
    platte.Base, platte.Tool = doc.Platine, kasten
    loch = b.zylinder("Detail_Loch", "loch", "dicke + 2 mm", "rand_x", "rand_y", "hoehe - dicke - 1 mm")
    b.schnitt("Detail_Ecke", platte, b.feld("Detail_Loecher", loch, "5", "5", "raster", "raster"))
    doc.recompute()


STUECKLISTE = [
    ("1", "1", '<<Lochrasterplatte Hartpapier, %d × >> % (<<Masse>>.laenge / 1 mm) + <<%d>> % (<<Masse>>.breite / 1 mm)'),
    ("2", "4", '<<Zylinderschraube ISO 4762 M3×%d>> % (<<Masse>>.schraube_l / 1 mm)'),
    ("3", "4", "<<Sechskantmutter ISO 4032 M3>>"), ("4", "7", "<<Kurzhubtaster 6 × 6, runder Stößel>>"),
    ("5", "3", "<<Kurzhubtaster 6 × 6, eckiger Stößel>>"), ("6", "10", "<<LED 5 mm, je 2 klar, blau, rot, gelb, grün>>"),
    ("7", "4", "<<IC DIP-16 in Fassung, 2× 74HC595, 2× CD4021B>>"), ("8", "4", "<<Kondensator, stehend>>"),
    ("9", "1", "<<XIAO ESP32-S3 auf Buchsenleisten>>"), ("10", "23", "<<Widerstand 0207, 20 stehend, 3 liegend>>"),
]


def blatt_tabellen(doc):
    """Erstellt die Stückliste und die Tabelle der Plattenmaße für die Zeichnung."""
    t = doc.addObject("Spreadsheet::Sheet", "Stueckliste")
    for s, w in zip("ABC", ("Pos.", "Menge", "Benennung")):
        t.set(f"{s}1", w)
    for n, (pos, menge, text) in enumerate(STUECKLISTE, 2):
        t.set(f"A{n}", pos)
        t.set(f"B{n}", menge)
        t.set(f"C{n}", "=" + text)
    for s, w in (("A", 40), ("B", 52), ("C", 330)):
        t.setColumnWidth(s, w)
    k = doc.addObject("Spreadsheet::Sheet", "Kennwerte")
    zeilen = [("Lochraster", '=str(<<Masse>>.spalten) + << × >> + str(<<Masse>>.zeilen) + << Löcher>>'), ("Lochabstand", "=<<Masse>>.raster"), ("Rasterloch Ø", "=<<Masse>>.loch"),
              ("Bohrung für M3 Ø", "=<<Masse>>.bohrung"), ("Plattendicke", "=<<Masse>>.dicke"), ("Werkstoff", "Hartpapier, einseitig Kupfer")]
    k.set("A1", "Merkmal")
    k.set("B1", "Wert aus dem Modell")
    for n, (x, y) in enumerate(zeilen, 2):
        k.set(f"A{n}", x)
        k.set(f"B{n}", y)
    k.setColumnWidth("A", 150)
    k.setColumnWidth("B", 220)
    for tab, ende in ((t, "C1"), (k, "B1")):
        tab.setStyle(f"A1:{ende}", "bold")
        tab.setAlignment(f"A1:{ende[0]}20", "left|vcenter")
        for z in range(1, 13):
            tab.setRowHeight(str(z), 20)
    doc.recompute()


# ------------------------------------------------------------------ Blätter
class Blatt:
    """Fasst die Ansichten, Texte und Tabellen eines TechDraw-Blatts zusammen."""

    def __init__(self, doc, name, titel, nr):
        """Legt das Blatt mit A3-Vorlage und ausgefülltem Schriftfeld an."""
        self.doc = doc
        self.b = doc.addObject("TechDraw::DrawPage", name)
        self.b.Label = f"Zeichnung {nr} · {titel}"
        v = doc.addObject("TechDraw::DrawSVGTemplate", "Vorlage_" + name)
        v.Template = VORLAGE
        self.b.Template = v
        self.b.ProjectionType = next(w for w in self.b.getEnumerationsOfProperty("ProjectionType") if w.lower().startswith("first"))
        t = v.EditableTexts
        t.update({"page_number": f"{nr} / 2", "fc-date": STAND, "Sachnummer": f"{NUMMER}-{nr}", "projekt": "Selection Panel, Prototyp 10 Kanäle", "document_type": "Studie",
                  "Genehmiger": "offen", "author_name": "Claude Opus 5.6 (KI)", "owner_1": "unger-robotics", "drawing_title": titel, "fc-sc": "1 : 1"})
        v.EditableTexts = t
        doc.recompute()
        self.b.ViewObject.doubleClicked()             # Blatt öffnen, sonst fehlt im PDF das Schriftfeld
        warte()

    def ansicht(self, name, titel, quellen, blick, rechts, x, y, massstab=1.0, verdeckt=False, dick=0.35):
        """Erzeugt eine Ansicht der angegebenen Bauteile auf dem Blatt."""
        o = self.doc.addObject("TechDraw::DrawViewPart", name)
        self.b.addView(o)
        o.Label, o.Source, o.Direction, o.XDirection = titel, quellen, V(*blick), V(*rechts)
        o.ScaleType, o.Scale, o.X, o.Y = "Custom", massstab, x, y
        o.HardHidden, o.SmoothVisible, o.SeamVisible = verdeckt, False, False
        self.doc.recompute()
        warte(bis=lambda: len(o.getVisibleEdges()) > 0)
        o.ViewObject.LineWidth, o.ViewObject.HiddenWidth, o.ViewObject.ArcCenterMarks = dick, 0.18, False
        return o

    def mass(self, a, name, art, x, y, text="%.2w", klammer=False, strecke=None, kante=None):
        """Maß an der Strecke S_<strecke oder name>; kante = (Objekt, "EdgeN") für Durchmesser."""
        d = self.doc.addObject("TechDraw::DrawViewDimension", "Mass_" + name)
        d.Type = art
        d.References2D = [(a, "")]
        d.References3D = [kante or (self.doc.getObject("S_" + (strecke or name)), "Edge1")]
        d.MeasureType = "Projected"                   # „True“ gäbe den räumlichen Abstand statt x oder y
        self.b.addView(d)
        d.FormatSpec, d.Arbitrary, d.X, d.Y = f"({text})" if klammer else text, False, x, y
        d.ViewObject.Font, d.ViewObject.Fontsize, d.ViewObject.Arrowsize, d.ViewObject.LineWidth = SCHRIFT, 3.5, 2.5, 0.18
        return d

    def text(self, name, zeilen, x, y, groesse=3.5):
        """Fügt einen Beschriftungstext auf dem Blatt ein."""
        t = self.doc.addObject("TechDraw::DrawViewAnnotation", "Text_" + name)
        self.b.addView(t)
        t.Text, t.Font, t.TextSize, t.X, t.Y = zeilen, SCHRIFT, groesse, x, y
        return t

    def position(self, a, nr, ausdruck_x, ausdruck_y, x, y):
        """Positionsnummer; der Zielpunkt folgt dem Modell, gemessen ab Mitte der Ansicht."""
        p = self.doc.addObject("TechDraw::DrawViewBalloon", f"Pos_{nr}")
        p.SourceView, p.Text, p.BubbleShape, p.EndType = a, str(nr), "Circular", "Dot"
        self.b.addView(p)
        p.setExpression("OriginX", pm.a(ausdruck_x))
        p.setExpression("OriginY", pm.a(ausdruck_y))
        p.X, p.Y = x, y
        p.ViewObject.Font, p.ViewObject.Fontsize, p.ViewObject.LineWidth = SCHRIFT, 3.5, 0.18
        return p

    def tabelle(self, blattname, ende, x, y, groesse=3.5):
        """Bindet einen Tabellenbereich aus dem Modell in die Zeichnung ein."""
        o = self.doc.addObject("TechDraw::DrawViewSpreadsheet", "Tab_" + blattname)
        self.b.addView(o)
        o.Source, o.CellStart, o.CellEnd, o.Font, o.TextSize, o.LineWidth, o.X, o.Y = self.doc.getObject(blattname), "A1", ende, SCHRIFT, groesse * 3.78, 0.35, x, y
        return o


def zusammenbau(doc):
    """Zeichnet den Zusammenbau mit Positionsnummern und Stückliste auf Blatt 1."""
    b = Blatt(doc, "Blatt1", "Selection Panel, Zusammenbau", 1)
    alle = [o for o in pm.teile(doc, False) if o.Name != "Lochraster" and not o.Name.endswith(("_Draht", "_Beine"))]
    vorn = b.ansicht("Vorderansicht", "Vorderansicht", alle, (0, -1, 0), (1, 0, 0), 128, 247)
    drauf = b.ansicht("Draufsicht", "Draufsicht", alle, (0, 0, 1), (1, 0, 0), 128, 142)
    links = b.ansicht("Seitenansicht", "Ansicht von links", alle, (-1, 0, 0), (0, -1, 0), 310, 247)
    b.ansicht("Raumbild", "Räumliche Ansicht", alle, (-0.75, -1.2, 1.05), (1.2, -0.75, 0), 318, 167, 0.7, dick=0.25)
    b.mass(vorn, "hoehe", "DistanceY", -92, -8, "%.1w")
    b.mass(vorn, "gesamt", "DistanceY", 92, 0, "%.1w", True)
    b.mass(vorn, "fussabstand_x", "DistanceX", 0, -32)
    b.mass(links, "fussabstand_y", "DistanceX", 0, -32)
    b.mass(drauf, "taster_y", "DistanceY", -91, -43, strecke="taster_rand")
    b.mass(drauf, "taster_x", "DistanceX", -73, -67, strecke="taster_rand")
    b.mass(drauf, "teilung", "DistanceX", -61, -59)
    b.mass(drauf, "led_y", "DistanceY", 90, -23, strecke="led_taster")
    b.mass(drauf, "led_versatz", "DistanceX", 58, -3, klammer=True, strecke="led_taster")

    def x(spalte):
        return f"rand_x + ({spalte} - 1) * raster - laenge / 2"

    def y(zeile):
        return f"rand_y + ({zeile} - 1) * raster - breite / 2"

    for nr, sp, ze, px, py in ((1, "spalten - 3", "12", 88, 10), (2, "spalten - 1", "zeilen - 1", 88, 58), (4, "teilung * 6", "4.6", -8, -60), (5, "teilung * 10", "4.6", 52, -60),
                               (6, "teilung * 5 - 1", "16.5", -28, 6), (7, "34.5", "29.5", 12, 58), (8, "29", "32", -12, 58), (9, "10", "29", -56, 58), (10, "teilung * 7 - 1", "19", 20, 10)):
        b.position(drauf, nr, x(sp), y(ze), px, py)
    b.position(vorn, 3, x("2"), "hoehe - dicke - mutter_h / 2 - (hoehe + leiste_h + 6.9 mm) / 2", -62, -14)
    b.tabelle("Stueckliste", "C11", 334, 83, 3.0)
    b.text("Bezug", ["Bezug A: Tisch, z = 0", "Bezug B: Vorderkante", "Bezug C: linke Kante", "Maß in Klammern: Hilfsmaß", "Lochraster und Drähte nicht gezeichnet,", "Kabel nicht im Modell"], 60, 38, 3.0)
    return b


def einzelteil(doc):
    """Zeichnet die Platine mit Bohrbild und Rasterdetail auf Blatt 2."""
    b = Blatt(doc, "Blatt2", "Lochrasterplatte, Bohrbild", 2)
    p = [doc.Platine]
    drauf = b.ansicht("Platte_oben", "Bestückungsseite", p, (0, 0, 1), (1, 0, 0), 130, 205)
    vorn = b.ansicht("Platte_vorn", "Dicke", p, (0, -1, 0), (1, 0, 0), 130, 118)
    ecke = b.ansicht("Einzelheit_X", "Einzelheit X (5 : 1)", [doc.Detail_Ecke], (0, 0, 1), (1, 0, 0), 325, 200, 5.0)
    b.mass(drauf, "laenge", "DistanceX", 0, -74, "%.1w")
    b.mass(drauf, "breite", "DistanceY", -100, 0, "%.1w")
    b.mass(drauf, "bohr_x", "DistanceX", 0, -62)
    b.mass(drauf, "bohr_y", "DistanceY", -90, 0)
    b.mass(drauf, "bohr_rand_x", "DistanceX", -88, -62, strecke="bohr_rand_l")
    b.mass(drauf, "bohr_rand_y", "DistanceY", 91, -58, strecke="bohr_rand_r")
    b.mass(drauf, "bohrung", "Diameter", 60, 60, "4× Ø%.1w", kante=(doc.Platine, bohrkante(doc)))
    b.mass(vorn, "dicke", "DistanceY", -90, 9, "%.1w")
    b.mass(ecke, "raster_x", "DistanceX", -4, -46)
    b.mass(ecke, "raster_y", "DistanceY", -47, -4)
    b.mass(ecke, "raster_rand_x", "DistanceX", -44, -54, strecke="raster_rand")
    b.mass(ecke, "raster_rand_y", "DistanceY", -57, -40, strecke="raster_rand")
    b.tabelle("Kennwerte", "B7", 98, 77, 3.0)
    b.text("Einzelheit", ["Einzelheit X (5 : 1)", "Ecke vorn links mit Lochraster"], 325, 256, 3.5)
    b.text("Bohrhinweis", ["Die vier Bohrungen für M3 liegen auf dem", "jeweils zweiten Rasterloch von der Ecke.", "Lochraster in der Draufsicht nicht gezeichnet.",
                           "Lochdurchmesser vor dem Fertigen nachmessen."], 190, 72, 3.0)
    return b


def massliste(doc):
    """Maßzahlen, wie sie auf den Blättern stehen."""
    return {o.Name[5:]: round(o.getRawValue(), 4) for o in doc.Objects if o.TypeId == "TechDraw::DrawViewDimension"}


def inhalt_zeigen(doc):
    """Blendet Ansichten, Maße und Texte ein. FreeCAD blendet sie mit dem Blatt aus, das Blatt bliebe beim nächsten Öffnen leer."""
    for name in ("Blatt1", "Blatt2"):
        for o in doc.getObject(name).Views:
            o.ViewObject.Visibility = False                              # nur ein Wechsel lädt die Ansicht wirklich
            o.ViewObject.Visibility = True


def blaetter_rechnen(doc):
    """Rechnet alle Ansichten neu und wartet, bis TechDraw im Hintergrund fertig ist. Erst dann stimmen die Maßzahlen."""
    ansichten = [o for o in doc.Objects if o.TypeId == "TechDraw::DrawViewPart"]
    for name in ("Blatt1", "Blatt2"):
        doc.getObject(name).ViewObject.Visibility = True
    inhalt_zeigen(doc)
    for o in ansichten:
        o.touch()
    doc.recompute()
    warte(0.5)
    warte(bis=lambda: all(len(o.getVisibleEdges()) > 0 for o in ansichten))
    for o in doc.Objects:
        if o.TypeId == "TechDraw::DrawViewDimension":
            o.touch()
    doc.recompute()
    warte(bis=lambda: all(massliste(doc).values()))


def pdf(doc, ziel):
    """Gibt beide Blätter in eine PDF-Datei aus."""
    blaetter_rechnen(doc)
    with tempfile.TemporaryDirectory() as t:
        teile = []
        for name in ("Blatt1", "Blatt2"):
            teile.append(os.path.join(t, name + ".pdf"))
            TechDrawGui.exportPageAsPdf(doc.getObject(name), teile[-1])
            warte()
            if os.path.getsize(teile[-1]) < 35000:                       # Rahmen und Schriftfeld allein haben 27 KB
                raise RuntimeError(f"{name} ist leer ausgegeben worden")
        if qpdf := shutil.which("qpdf"):
            subprocess.run([qpdf, "--empty", "--pages", *teile, "--", ziel], check=True)
        else:
            subprocess.run(["pdfunite", *teile, ziel], check=True)


def aufraeumen(doc):
    """Beim Öffnen soll nur das Panel sichtbar sein."""
    pm.aussehen(doc)
    for o in doc.Objects:
        if o.ViewObject and (o.TypeId.startswith("Fem::") or o.isDerivedFrom("Fem::FemMeshObject") or o.isDerivedFrom("Fem::FemResultObject") or o.isDerivedFrom("TechDraw::DrawPage")):
            o.ViewObject.Visibility = False
    inhalt_zeigen(doc)


def bohrkante(doc):
    """Kante der Bohrung hinten rechts auf der Plattenoberseite, über die Lage gesucht."""
    hr, z = doc.Schraube_HR.Placement.Base, pm.mass(doc, "hoehe")
    return next(f"Edge{i}" for i, e in enumerate(doc.Platine.Shape.Edges, 1)
                if e.Curve.TypeId == "Part::GeomCircle" and (e.Curve.Center - V(hr.x, hr.y, z)).Length < 1e-6)


def speichern(doc, ziel):
    """Speichert die FCStd-Datei im Zielordner ohne zusätzliche Sicherungskopie."""
    App.ParamGet("User parameter:BaseApp/Preferences/Document").SetBool("CreateBackupFiles", False)      # gilt nur im Profil von bauen.py
    doc.saveAs(os.path.join(ziel, pm.NAME + ".FCStd"))


def neu(ziel, melde):
    """Legt Modell und Zeichnungsblätter einmalig an."""
    doc = pm.baue()
    massstrecken(doc)
    blatt_tabellen(doc)
    zusammenbau(doc)
    einzelteil(doc)
    aufraeumen(doc)
    speichern(doc, ziel)
    melde("Selection-Panel.FCStd angelegt")


def ableiten(ziel, melde):
    """Öffnet die FCStd und leitet FEM-Ergebnis, PDF, STEP und Netze daraus ab."""
    t0 = time.time()
    doc = pm.oeffne(ziel)
    # Auch beim Ableiten einer vorhandenen FCStd die eingebetteten Rahmen erneuern.
    for obj in doc.Objects:
        if obj.TypeId == "TechDraw::DrawSVGTemplate":
            texte = obj.EditableTexts
            texte["author_name"] = "Claude + Codex"
            obj.Template = VORLAGE
            obj.EditableTexts = {k: texte[k] for k in obj.EditableTexts if k in texte}
    doc.recompute()
    pm.e_faktor_eintragen(doc, os.path.join(ziel, "FEM"))
    with tempfile.TemporaryDirectory() as t:
        erg = {f: k for f, (k, _) in pf.alles(doc, t).items()}
    melde(f"FEM {time.time() - t0:.1f} s")
    doc.Mass_bohrung.References3D = [(doc.Platine, bohrkante(doc))]
    pdf(doc, os.path.join(ziel, pm.NAME + "-Zeichnung-A3.pdf"))
    import ImportGui
    ImportGui.export([o for o in pm.teile(doc, False) if o.Name != "Lochraster"], os.path.join(ziel, pm.NAME + ".step"))
    netze = pn.schreibe(doc, os.path.join(ziel, "Quellen", "netze.json"))
    aufraeumen(doc)
    speichern(doc, ziel)
    pn.stand_eintragen(ziel, doc, {"Selection-Panel-Zeichnung-A3.pdf": "geometrie", "Selection-Panel.step": "geometrie", "Quellen/netze.json": "anzeige", "FEM/Ergebnis.json": "fem"},
                       {"FEM/Ergebnis.json": {"faelle": erg, "masse_zeichnung_mm": massliste(doc)}})
    melde(f"fertig {time.time() - t0:.1f} s, {netze} Dreiecke · " + ", ".join(f"{f}: {k['durchbiegung_taster_mm']:.3f} mm" for f, k in erg.items()))


if os.environ.get("PROTOKOLL"):
    QtCore.QLocale.setDefault(QtCore.QLocale(QtCore.QLocale.German))     # Maßzahlen mit Komma
    fehler = 0
    with open(os.environ["PROTOKOLL"], "w", encoding="utf-8") as prot:
        try:
            {"neu": neu, "ableiten": ableiten}[os.environ["SCHRITT"]](os.environ["PANEL"], lambda s: (prot.write(s + "\n"), prot.flush()))
        except Exception:
            prot.write(traceback.format_exc())
            fehler = 1
    with open(os.environ["PROTOKOLL"], encoding="utf-8") as prot:
        os.write(1, prot.read().encode())
    os.remove(os.environ["PROTOKOLL"])
    os._exit(fehler)
