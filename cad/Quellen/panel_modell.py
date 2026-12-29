"""Baut das Selection Panel (Lochraster-Prototyp, 10 Kanäle) als parametrisches FreeCAD-Modell.

Dieses Modul legt Tabellen, Platine, Befestigung, Bauteile und Hilfskörper an. FEM, Zeichnung und
Netzausgabe stehen in panel_fem.py, panel_zeichnung.py und panel_netze.py und lesen nur dieses Modell.

Bezüge
  A  Tischebene, z = 0                 Höhenbezug; Plattenoberseite liegt bei z = hoehe
  B  vordere Längskante, y = 0         Tasterseite
  C  linke Kante, x = 0                Blick auf die Bestückung, USB hinten
  Raster: Loch (1, 1) liegt vorn links. Bauteile hängen an Spalte und Zeile, nicht an mm.

Jedes Maß steht einmal in der Tabelle „Masse“, jede Lage einmal in „Lage“. Maße in mm, Kräfte in N.
"""
import hashlib
import json
import os
import re

import Draft
import FreeCAD as App
import Part

V = App.Vector
NAME = "Selection-Panel"

MASSE = [
    # Kürzel, Wert oder Formel, Einheit, Herkunft, Bedeutung
    ("laenge", "160", "mm", "Europakarte 100 × 160", "Platine, lange Seite; im Foto 159 ± 1"),
    ("breite", "100", "mm", "Europakarte 100 × 160", "Platine, kurze Seite; im Foto 99,8 ± 1"),
    ("dicke", "1.6", "mm", "von Jan bestätigt, 29.12.2026", "Plattendicke"),
    ("hoehe", "30", "mm", "Vorgabe 3 cm; Video 30,2 ± 0,6", "Tisch bis Plattenoberseite"),
    ("raster", "2.54", "mm", "Lochraster 1/10 Zoll", "Lochabstand"),
    ("loch", "1", "mm", "angenommen, messen", "Durchmesser der Rasterlöcher"),
    ("rand_min", "1.7", "mm", "aus Lochzahl", "kleinster Abstand Lochmitte bis Kante"),
    ("spalten", "floor((laenge - 2 * rand_min) / raster) + 1", "", "Formel; im Foto 62", "Lochspalten"),
    ("zeilen", "floor((breite - 2 * rand_min) / raster) + 1", "", "Formel; im Foto 39", "Lochzeilen"),
    ("rand_x", "(laenge - (spalten - 1) * raster) / 2", "", "Formel", "Kante C bis Spalte 1"),
    ("rand_y", "(breite - (zeilen - 1) * raster) / 2", "", "Formel", "Kante B bis Zeile 1"),
    ("schraube_d", "3", "mm", "ISO 4762 M3", "Gewinde; Schraube ist zugleich Fuß"),
    ("schraube_l", "hoehe", "", "Formel", "Länge ab Kopfauflage, also M3×30"),
    ("kopf_d", "5.5", "mm", "ISO 4762 M3", "Kopfdurchmesser"),
    ("kopf_h", "3", "mm", "ISO 4762 M3", "Kopfhöhe"),
    ("sechskant", "2.5", "mm", "ISO 4762 M3", "Innensechskant, Schlüsselweite"),
    ("mutter_sw", "5.5", "mm", "ISO 4032 M3", "Schlüsselweite"),
    ("mutter_h", "2.4", "mm", "ISO 4032 M3", "Mutterhöhe"),
    ("bohrung", "3.2", "mm", "Durchgangsloch M3, fein", "vier Bohrungen, je zweites Loch von der Ecke"),
    ("teilung", "5", "", "Foto, ausgezählt", "Löcher von Kanal zu Kanal (12,7 mm)"),
    ("taster_b", "6", "mm", "Datenblatt PHAP33, S. C-13", "Gehäuse 6 × 6"),
    ("taster_h", "3.6", "mm", "Datenblatt PHAP33, S. C-13", "Gehäusehöhe"),
    ("taster_l", "4.3", "mm", "Datenblatt PHAP3301", "Gehäuseboden bis Stößel, Taster 1–7"),
    ("kappe_l", "7.5", "mm", "Datenblatt PHAP3303", "Gehäuseboden bis Stößel, Taster 8–10"),
    ("taster_d", "3.5", "mm", "Datenblatt PHAP33, S. C-13", "Stößeldurchmesser"),
    ("taster_hub", "0.25", "mm", "Datenblatt PHAP33, S. C-13", "Schaltweg"),
    ("taster_luft", "1.5", "mm", "Video, geschätzt", "Platine bis Gehäuseboden"),
    ("led_d", "5", "mm", "Schaltplan Rev. 1.4", "LED 5 mm"),
    ("led_h", "8.6", "mm", "übliche Bauform", "Bund bis Kuppe"),
    ("led_bund", "5.8", "mm", "übliche Bauform", "Bunddurchmesser"),
    ("fassung_l", "20.3", "mm", "übliche Bauform DIP-16", "IC-Fassung, Länge"),
    ("fassung_b", "10.2", "mm", "übliche Bauform DIP-16", "IC-Fassung, Breite"),
    ("fassung_h", "4.5", "mm", "übliche Bauform DIP-16", "IC-Fassung, Höhe"),
    ("ic_l", "19.3", "mm", "übliche Bauform DIP-16", "IC, Länge"),
    ("ic_b", "6.35", "mm", "übliche Bauform DIP-16", "IC, Breite"),
    ("ic_h", "3.5", "mm", "übliche Bauform DIP-16", "IC, Höhe"),
    ("elko_d", "5", "mm", "Foto, geschätzt", "Kondensator, Durchmesser"),
    ("elko_h", "11", "mm", "Foto, geschätzt", "Kondensator, Höhe"),
    ("leiste_h", "8.5", "mm", "übliche Bauform 1 × 7", "Buchsenleiste, Höhe"),
    ("xiao_l", "21", "mm", "firmware/docs/HARDWARE.md", "XIAO ESP32-S3, Länge"),
    ("xiao_b", "17.8", "mm", "firmware/docs/HARDWARE.md", "XIAO ESP32-S3, Breite"),
    ("wider_d", "2.5", "mm", "Bauform 0207", "Widerstand, Durchmesser"),
    ("wider_l", "6.5", "mm", "Bauform 0207", "Widerstand, Länge"),
    ("draht", "0.6", "mm", "Bauform 0207", "Anschlussdraht"),
    ("kraft", "2.1", "N", "Datenblatt PHAP33: 1,6 ± 0,5", "Last auf einen Taster, oberer Grenzwert"),
    ("last_taster", "6", "", "gewählt, nahe Plattenmitte", "Taster, auf den die FEM-Last wirkt (1–10)"),
    ("e_modul", "7000", "MPa", "Amsler & Frey, HP 2061", "Biege-E-Modul Hartpapier, ohne Löcher"),
    ("e_faktor", "1", "", "FEM/Lochstreifen.json", "Biegesteifigkeit gelocht / ungelocht"),
    ("netz", "3", "mm", "gewählt, siehe Netzstudie", "größte Kantenlänge der FEM-Elemente"),
    ("pfeil_je_n", "12", "mm", "gewählt, nur Anzeige", "Länge des Kraftpfeils je 1 N"),
    ("pfeil_d", "3", "mm", "gewählt, nur Anzeige", "Kraftpfeil, Schaftdurchmesser"),
]

LAGE = (
    # Bauteil, Spalte, Zeile; halbe Zahlen liegen zwischen zwei Löchern
    [(f"T{n:02d}", f"<<Masse>>.teilung * {n}", "5.5") for n in range(1, 11)]
    + [(f"LED{n:02d}", f"<<Masse>>.teilung * {n} - 1", "16.5") for n in range(1, 11)]
    + [(f"RL{n:02d}", f"<<Masse>>.teilung * {n} - 1", "19") for n in range(1, 11)]
    + [(f"RT{n:02d}", f"<<Masse>>.teilung * {n} - 1", "10") for n in range(1, 11)]
    + [("IC1", "23.5", "30.5"), ("IC2", "34.5", "30.5"), ("IC3", "45.5", "30.5"), ("IC4", "56.5", "30.5")]
    + [("C1", "18", "32"), ("C2", "29", "32"), ("C3", "40", "32"), ("C4", "51", "32")]
    + [("BL1", "7", "33"), ("BL2", "13", "33"), ("SL3", "14", "33"), ("XIAO", "10", "33")]
    + [("RQ1", "3", "32"), ("RQ2", "35", "35"), ("RQ3", "58", "36")]
)

FARBEN = {
    "hartpapier": "#C98F45", "loch": "#2A1A0C", "stahl": "#B9BDC2", "schwarz": "#17181B", "metall": "#8F9298",
    "led_klar": "#E8EEF2", "led_blau": "#1F4FD8", "led_rot": "#D8261F", "led_gelb": "#E6C71E", "led_gruen": "#1E9E4A",
    "blau": "#2F7FB8", "platine_sw": "#1C2422", "schirm": "#D9DCDD", "pfeil": "#C2187A", "tisch": "#9A6B3E", "gold": "#C9A24B",
}
LED_FARBEN = ["klar", "klar", "blau", "blau", "rot", "rot", "gelb", "gelb", "gruen", "gruen"]
ECKIG_AB = 8                                          # Taster 8 bis 10 haben im Foto einen eckigen Stößel

_alias = re.compile(r"\b(" + "|".join(sorted((z[0] for z in MASSE), key=len, reverse=True)) + r")\b")


def a(ausdruck):
    """Ersetzt Kürzel aus der Tabelle durch den vollen Bezug, z. B. dicke -> <<Masse>>.dicke."""
    return _alias.sub(r"<<Masse>>.\1", ausdruck)


def mass(doc, name):
    """Liefert den Wert eines Kürzels als Zahl in mm, N, MPa oder ohne Einheit."""
    w = getattr(doc.Masse, name)
    if hasattr(w, "getValueAs"):
        return float(w.getValueAs("MPa" if name == "e_modul" else "N" if name == "kraft" else "mm"))
    return float(w)


# ------------------------------------------------------------------ Tabellen
def tabellen(doc):
    """Legt die Tabellen für Maße, Bauteillage und Tasterstellung an."""
    t = doc.addObject("Spreadsheet::Sheet", "Masse")
    t.Label = "Masse"
    for s, wort in zip("ABCD", ["Kürzel", "Wert", "Herkunft", "Bedeutung"]):
        t.set(f"{s}1", wort)
        t.setStyle(f"{s}1", "bold")
    for n, (kurz, wert, einheit, herkunft, bedeutung) in enumerate(MASSE, 2):
        t.set(f"A{n}", kurz)
        t.set(f"B{n}", f"={wert} {einheit}".strip())
        t.setAlias(f"B{n}", kurz)
        t.set(f"C{n}", herkunft)
        t.set(f"D{n}", bedeutung)
    for s, w in (("A", 90), ("B", 90), ("C", 210), ("D", 330)):
        t.setColumnWidth(s, w)
    la = doc.addObject("Spreadsheet::Sheet", "Lage")
    for s, wort in zip("ABC", ["Bauteil", "Spalte", "Zeile"]):
        la.set(f"{s}1", wort)
        la.setStyle(f"{s}1", "bold")
    for n, (kurz, sp, ze) in enumerate(LAGE, 2):
        la.set(f"A{n}", kurz)
        la.set(f"B{n}", "=" + sp)
        la.setAlias(f"B{n}", kurz + "_sp")
        la.set(f"C{n}", "=" + ze)
        la.setAlias(f"C{n}", kurz + "_ze")
    st = doc.addObject("Spreadsheet::Sheet", "Stellung")
    for n, (kurz, wert, text) in enumerate([("aktiv", "0", "gedrückter Taster 1–10, 0 = keiner"), ("druck", "0", "0 = Kraftpfeil oben, 1 = Schaltweg erreicht"),
                                            ("abstand", "15 mm", "Kraftpfeil über dem Stößel bei druck = 0"),
                                            # Zwischenwerte statt geschachtelter Bedingungen: FreeCAD speichert deren Klammern nicht mit
                                            ("pfeil_nr", "aktiv < 1 ? 1 : aktiv", "Taster unter dem Kraftpfeil (Formel)"),
                                            ("stoessel_l", f"pfeil_nr >= {ECKIG_AB} ? <<Masse>>.kappe_l : <<Masse>>.taster_l", "Stößelhöhe dieses Tasters (Formel)")], 1):
        st.set(f"A{n}", kurz)
        st.set(f"B{n}", "=" + wert)
        st.setAlias(f"B{n}", kurz)
        st.set(f"C{n}", text)
    st.setColumnWidth("C", 300)
    doc.recompute()


# ------------------------------------------------------------------ Bausteine
def setz(o, **werte):
    """Setzt Eigenschaften als Ausdruck. x, y, z meinen die Lage, Texte dürfen Kürzel aus „Masse“ enthalten."""
    for k, w in werte.items():
        pfad = {"x": "Placement.Base.x", "y": "Placement.Base.y", "z": "Placement.Base.z"}.get(k, k)
        if isinstance(w, str):
            o.setExpression(pfad, a(w))
        elif k in "xyz":
            setattr(o.Placement.Base, k, w)
        else:
            setattr(o, k, w)
    return o


class Bau:
    """Sammelt die Objekte einer Gruppe und erzeugt Grundkörper mit Ausdrücken."""

    def __init__(self, doc, gruppe, label):
        """Richtet eine Gruppe für die zusammengehörigen Bauteile im Dokument ein."""
        self.doc = doc
        self.g = doc.addObject("App::DocumentObjectGroup", gruppe)
        self.g.Label = label

    def neu(self, typ, name, **werte):
        """Erzeugt ein Objekt in der Gruppe und bindet seine Maße an Ausdrücke."""
        o = self.doc.addObject(typ, name)
        self.g.addObject(o)
        return setz(o, **werte)

    def quader(self, name, lx, ly, lz, x="0 mm", y="0 mm", z="0 mm"):
        """Quader, in x und y mittig auf (x, y), Unterseite bei z."""
        return self.neu("Part::Box", name, Length=lx, Width=ly, Height=lz, x=f"{x} - ({lx}) / 2", y=f"{y} - ({ly}) / 2", z=z)

    def zylinder(self, name, d, h, x="0 mm", y="0 mm", z="0 mm"):
        """Erzeugt einen Zylinder mit der Grundfläche auf Höhe z."""
        return self.neu("Part::Cylinder", name, Radius=f"({d}) / 2", Height=h, x=x, y=y, z=z)

    def vereinigung(self, name, teile):
        """Vereinigt die angegebenen Formen zu einem Objekt."""
        o = self.neu("Part::MultiFuse", name)
        o.Shapes = teile
        return o

    def schnitt(self, name, basis, werkzeug):
        """Zieht das Werkzeug vom Grundkörper ab."""
        o = self.neu("Part::Cut", name)
        o.Base, o.Tool = basis, werkzeug
        return o

    def feld(self, name, teil, nx, ny, ix, iy):
        """Ordnet Kopien eines Bauteils in einem rechteckigen Raster an."""
        o = Draft.make_ortho_array(teil, V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), 1, 1, 1, use_link=False)
        o.Label = name
        self.g.addObject(o)
        return setz(o, NumberX=nx, NumberY=ny, **{"IntervalX.x": ix, "IntervalY.y": iy})


# ------------------------------------------------------------------ Platine und Befestigung
ECKEN = [("VL", "2", "2"), ("VR", "spalten - 1", "2"), ("HL", "2", "zeilen - 1"), ("HR", "spalten - 1", "zeilen - 1")]


def ort(sp, ze):
    """Berechnet die Ausdrücke für die Lage einer Rasterbohrung aus Spalte und Zeile."""
    return f"rand_x + ({sp} - 1) * raster", f"rand_y + ({ze} - 1) * raster"


def skizze_umriss(b):
    """Rechteck 160 × 100, Ecke vorn links im Ursprung, voll bestimmt."""
    import Sketcher
    s = b.neu("Sketcher::SketchObject", "Skizze_Umriss")
    l, w = mass(b.doc, "laenge"), mass(b.doc, "breite")
    p = [V(0, 0, 0), V(l, 0, 0), V(l, w, 0), V(0, w, 0)]
    nr = [s.addGeometry(Part.LineSegment(p[i], p[(i + 1) % 4]), False) for i in range(4)]
    for i in range(4):
        s.addConstraint(Sketcher.Constraint("Coincident", nr[i], 2, nr[(i + 1) % 4], 1))
        s.addConstraint(Sketcher.Constraint("Horizontal" if i % 2 == 0 else "Vertical", nr[i]))
    s.addConstraint(Sketcher.Constraint("Coincident", nr[0], 1, -1, 1))
    for name, art, linie, wert in (("laenge", "DistanceX", nr[0], l), ("breite", "DistanceY", nr[1], w)):
        c = s.addConstraint(Sketcher.Constraint(art, linie, 1, linie, 2, wert))
        s.renameConstraint(c, name)
        s.setExpression("Constraints." + name, a(name))
    return setz(s, z="hoehe - dicke")


def platine(doc):
    """Erstellt die Platte mit Befestigungsbohrungen und Lochraster."""
    b = Bau(doc, "G02_Platine", "02 Platine")
    s = skizze_umriss(b)
    roh = b.neu("Part::Extrusion", "Platine_roh")
    roh.Base, roh.DirMode, roh.Dir, roh.Solid = s, "Custom", V(0, 0, 1), True
    setz(roh, LengthFwd="dicke")
    bohrer = [b.zylinder(f"Bohrer_{n}", "bohrung", "dicke + 4 mm", *ort(sp, ze), "hoehe - dicke - 2 mm") for n, sp, ze in ECKEN]
    werkzeug = b.neu("Part::Compound", "Bohrer")
    werkzeug.Links = bohrer
    p = b.schnitt("Platine", roh, werkzeug)
    p.Label = "Platine 160 × 100"
    # Lochraster als vier Felder: So bleiben die Stellen der vier Schraubenbohrungen frei.
    felder = []
    for n, (sp, ze, nx, ny, ix, iy) in enumerate([("1", "3", "spalten", "zeilen - 4", "raster", "raster"), ("1", "1", "spalten", "2", "raster", "(zeilen - 1) * raster"),
                                                  ("3", "2", "spalten - 4", "2", "raster", "(zeilen - 3) * raster"), ("1", "2", "2", "2", "(spalten - 1) * raster", "(zeilen - 3) * raster")], 1):
        z = b.zylinder(f"Rasterloch_{n}", "loch", "dicke + 0.04 mm", *ort(sp, ze), "hoehe - dicke - 0.02 mm")
        felder.append(b.feld(f"Rasterfeld_{n}", z, nx, ny, ix, iy))
    r = b.neu("Part::Compound", "Lochraster")
    r.Links = felder
    doc.recompute()
    return p


def befestigung(doc):
    """Montiert Schrauben und Muttern an den vier Befestigungspunkten."""
    b = Bau(doc, "G03_Befestigung", "03 Befestigung")
    v = Bau(doc, "G08_Vorlagen", "08 Vorlagen (ausgeblendet)")
    schaft = v.zylinder("Schaft", "schraube_d", "schraube_l")
    kopf = v.zylinder("Kopf", "kopf_d", "kopf_h", z="schraube_l")
    sechs = v.neu("Part::Prism", "Sechskant", Circumradius="sechskant / sqrt(3)", Height="kopf_h", z="schraube_l + 1.7 mm")
    sechs.Polygon = 6
    schraube = v.schnitt("V_Schraube", v.vereinigung("Schraube_voll", [schaft, kopf]), sechs)
    mr = v.neu("Part::Prism", "Mutter_roh", Circumradius="mutter_sw / sqrt(3)", Height="mutter_h")
    mr.Polygon = 6
    mutter = v.schnitt("V_Mutter", mr, v.zylinder("Mutter_loch", "schraube_d", "mutter_h"))
    for n, sp, ze in ECKEN:
        x, y = ort(sp, ze)
        verweis(b, f"Schraube_{n}", schraube, "stahl", x, y, "0 mm")
        verweis(b, f"Mutter_{n}", mutter, "stahl", x, y, "hoehe - dicke - mutter_h")
    return v


def ohne_eigenlage(v, o):
    """Packt eine Vorlage mit eigener Placement in einen Verbund. Verknüpfungen lassen die Eigenlage sonst weg."""
    if o.TypeId in ("Part::MultiFuse", "Part::Cut", "Part::Compound"):
        return o
    c = v.neu("Part::Compound", o.Name + "_Vorlage")
    c.Links = [o]
    return c


def verweis(b, name, vorlage, farbe, x, y, z):
    """Verknüpfung auf eine Vorlage. Die Farbe steht als Eigenschaft im Modell und gilt für alle Ableitungen."""
    o = b.neu("App::Link", name)
    o.LinkedObject = vorlage
    o.addProperty("App::PropertyString", "Farbe", "Panel", "Farbname aus FARBEN")
    o.Farbe = farbe
    return setz(o, x=x, y=y, z=z)


# ------------------------------------------------------------------ Bauteile
def vorlagen(v):
    """Vorlagen im eigenen Ursprung: z = 0 ist die Plattenoberseite, x/y die Lage aus der Tabelle „Lage“."""
    t = {}
    u = "taster_luft"
    t["gehaeuse"] = v.quader("V_Tastergehaeuse", "taster_b", "taster_b", "taster_h - 0.2 mm", z=u)
    blech = v.quader("Tasterblech_voll", "taster_b", "taster_b", "0.2 mm", z=f"{u} + taster_h - 0.2 mm")
    t["blech"] = v.schnitt("V_Tasterblech", blech, v.zylinder("Tasterblech_loch", "taster_d + 0.3 mm", "0.2 mm", z=f"{u} + taster_h - 0.2 mm"))
    beine = []
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        beine.append(v.quader(f"Tasterbein_{i}", "0.7 mm", "0.3 mm", "taster_luft + dicke + 1.3 mm", x=f"{sx} * raster", y=f"{sy} * 1.5 * raster", z="-dicke - 0.8 mm"))
        beine.append(v.quader(f"Tasterarm_{i}", "0.7 mm", "1.5 * raster - taster_b / 2 + 0.15 mm", "0.3 mm", x=f"{sx} * raster",
                              y=f"{sy} * (1.5 * raster + 0.15 mm + taster_b / 2) / 2", z=f"{u} + 0.2 mm"))
    t["beine"] = v.vereinigung("V_Tasterbeine", beine)
    t["rund"] = v.zylinder("V_Stoessel_rund", "taster_d", "taster_l - taster_h + 1 mm", z=f"{u} + taster_h - 1 mm")
    schaft = v.zylinder("Stoessel_schaft", "taster_d", "taster_l - taster_h + 1 mm", z=f"{u} + taster_h - 1 mm")
    hals = v.quader("Stoessel_hals", "2 mm", "2 mm", "kappe_l - taster_l", z=f"{u} + taster_l")
    kopf = v.quader("Stoessel_kopf", "3 mm", "3 mm", "2 mm", z=f"{u} + kappe_l - 2 mm")
    t["eckig"] = v.vereinigung("V_Stoessel_eckig", [schaft, hals, kopf])
    bund = v.zylinder("LED_bund", "led_bund", "1 mm", z="0.5 mm")
    rohr = v.zylinder("LED_rohr", "led_d", "led_h - led_d / 2", z="0.5 mm")
    kuppe = v.neu("Part::Sphere", "LED_kuppe", Radius="led_d / 2", z="0.5 mm + led_h - led_d / 2")
    beinchen = [v.quader(f"LED_bein_{i}", "0.5 mm", "0.5 mm", "dicke + 1.8 mm", y=f"{s} * raster / 2", z="-dicke - 0.8 mm") for i, s in enumerate((-1, 1))]
    t["led"] = v.vereinigung("V_LED", [bund, rohr, kuppe])
    t["ledbeine"] = v.neu("Part::Compound", "V_LED_Beine")
    t["ledbeine"].Links = beinchen
    t["fassung"] = v.quader("V_Fassung", "fassung_l", "fassung_b", "fassung_h")
    ic = v.quader("IC_voll", "ic_l", "ic_b", "ic_h", z="fassung_h + 0.3 mm")
    kerbe = v.zylinder("IC_kerbe", "1.6 mm", "1 mm", x="-ic_l / 2", z="fassung_h + ic_h - 0.3 mm")
    t["ic"] = v.schnitt("V_IC", ic, kerbe)
    bein = v.quader("IC_bein", "1.2 mm", "0.5 mm", "2.2 mm", x="-3.5 * raster", y="-ic_b / 2 - 0.25 mm", z="fassung_h")
    t["icbeine"] = v.feld("V_IC_Beine", bein, "8", "2", "raster", "ic_b + 0.5 mm")
    t["elko"] = v.zylinder("V_Elko", "elko_d", "elko_h", z="0.5 mm")
    t["elkodeckel"] = v.zylinder("V_Elkodeckel", "elko_d - 1 mm", "0.05 mm", z="0.5 mm + elko_h")
    leiste = v.quader("Leiste_voll", "raster", "7 * raster", "leiste_h")
    loecher = v.feld("Leiste_loecher", v.quader("Leiste_loch", "1 mm", "1 mm", "3 mm", y="-3 * raster", z="leiste_h - 2.9 mm"), "1", "7", "raster", "raster")
    t["leiste"] = v.schnitt("V_Buchsenleiste", leiste, loecher)
    t["stummel"] = v.quader("V_Leistenrest", "raster", "7 * raster", "5 mm")
    x0 = "leiste_h"                                   # Unterkante des Moduls sitzt auf den Buchsenleisten
    t["stift"] = v.neu("Part::Compound", "V_XIAO_Stiftleisten")
    t["stift"].Links = [v.quader(f"XIAO_stift_{i}", "raster", "7 * raster", "2.5 mm", x=f"{s} * 3 * raster", z=x0) for i, s in enumerate((-1, 1))]
    t["xiao"] = v.quader("V_XIAO", "xiao_b", "xiao_l", "1.2 mm", z=f"{x0} + 2.5 mm")
    t["schirm"] = v.quader("V_XIAO_Schirm", "12.2 mm", "12 mm", "1.9 mm", y="-1.6 mm", z=f"{x0} + 3.7 mm")
    t["usb"] = v.quader("V_XIAO_USB", "9 mm", "7.4 mm", "3.2 mm", y="xiao_l / 2 - 2.4 mm", z=f"{x0} + 3.7 mm")
    # Widerstand stehend: Körper über Loch 1, Drahtbogen zurück zu Loch 2 (eine Zeile davor)
    t["rsteh"] = v.zylinder("V_R_stehend", "wider_d", "wider_l", z="1 mm")
    bogen = v.neu("Part::Torus", "R_bogen", Radius1="raster / 2", Radius2="draht / 2", y="-raster / 2", z="wider_l + 1.5 mm")
    bogen.Angle3 = 180
    bogen.Placement.Rotation = App.Rotation(V(1, 1, 1), 120)          # Ring steht senkrecht in der y-z-Ebene
    t["rdraht"] = v.neu("Part::Compound", "V_R_Draht")
    t["rdraht"].Links = [bogen, v.zylinder("R_draht_1", "draht", "wider_l + dicke + 2.3 mm", z="-dicke - 0.8 mm"),
                         v.zylinder("R_draht_2", "draht", "wider_l + dicke + 2.3 mm", y="-raster", z="-dicke - 0.8 mm")]
    # Widerstand liegend, Achse entlang der Spalte, Anschlüsse vier Löcher auseinander
    rl = v.zylinder("V_R_liegend", "wider_d", "wider_l", y="wider_l / 2", z="wider_d / 2 + 0.2 mm")
    dl = v.zylinder("R_liegend_achse", "draht", "4 * raster", y="2 * raster", z="wider_d / 2 + 0.2 mm")
    for o in (rl, dl):
        o.Placement.Rotation = App.Rotation(V(1, 0, 0), 90)
    t["rliegt"] = rl
    t["rlddraht"] = v.neu("Part::Compound", "V_R_liegend_Draht")
    t["rlddraht"].Links = [dl] + [v.zylinder(f"R_liegend_{i}", "draht", "dicke + wider_d / 2 + 1 mm", y=f"{s} * 2 * raster", z="-dicke - 0.8 mm") for i, s in enumerate((-1, 1))]
    return {k: ohne_eigenlage(v, o) for k, o in t.items()}


def bauteile(doc, v):
    """Bestückt das Panel mit Tastern, LEDs und Elektronik aus den Vorlagen."""
    t = vorlagen(v)
    gt, gl, ge = Bau(doc, "G04_Taster", "04 Taster"), Bau(doc, "G05_LED", "05 LED"), Bau(doc, "G06_Elektronik", "06 Elektronik")

    def setze_teile(b, kurz, teile):
        x, y = ort(f"<<Lage>>.{kurz}_sp", f"<<Lage>>.{kurz}_ze")
        for rest, vorlage, farbe in teile:
            verweis(b, f"{kurz}_{rest}", t[vorlage], farbe, x, y, "hoehe")

    for n in range(1, 11):
        kurz = f"T{n:02d}"
        eckig = n >= ECKIG_AB
        setze_teile(gt, kurz, [("Gehaeuse", "gehaeuse", "schwarz"), ("Blech", "blech", "schwarz" if eckig else "metall"), ("Beine", "beine", "stahl"),
                               ("Stoessel", "eckig" if eckig else "rund", "schwarz")])
        setz(doc.getObject(f"{kurz}_Stoessel"), z=f"hoehe - (<<Stellung>>.aktiv == {n} ? <<Stellung>>.druck * taster_hub : 0 mm)")
        setze_teile(gl, f"LED{n:02d}", [("Koerper", "led", "led_" + LED_FARBEN[n - 1]), ("Beine", "ledbeine", "stahl")])
        for kopf in ("RL", "RT"):
            setze_teile(ge, f"{kopf}{n:02d}", [("Koerper", "rsteh", "blau"), ("Draht", "rdraht", "stahl")])
    for n in range(1, 5):
        setze_teile(ge, f"IC{n}", [("Fassung", "fassung", "schwarz"), ("Gehaeuse", "ic", "schwarz"), ("Beine", "icbeine", "stahl")])
        setze_teile(ge, f"C{n}", [("Koerper", "elko", "schwarz"), ("Deckel", "elkodeckel", "schirm")])
    for kurz in ("BL1", "BL2"):
        setze_teile(ge, kurz, [("Leiste", "leiste", "schwarz")])
    setze_teile(ge, "SL3", [("Leiste", "stummel", "schwarz")])
    setze_teile(ge, "XIAO", [("Stiftleisten", "stift", "schwarz"), ("Platine", "xiao", "platine_sw"), ("Schirm", "schirm", "schirm"), ("USB", "usb", "stahl")])
    for n in range(1, 4):
        setze_teile(ge, f"RQ{n}", [("Koerper", "rliegt", "blau"), ("Draht", "rlddraht", "stahl")])


def hilfskoerper(doc, v):
    """Tisch und Kraftpfeil gehören nicht zum Panel, stehen aber im Modell, damit Film und Simulation nichts dazuerfinden."""
    b = Bau(doc, "G07_Hilfskoerper", "07 Hilfskörper (nicht Teil des Panels)")
    tisch = v.quader("V_Tisch", "2.2 * laenge", "2.6 * breite", "18 mm")
    verweis(b, "Tisch", ohne_eigenlage(v, tisch), "tisch", "laenge / 2", "breite / 2", "-18 mm")
    # Kraftpfeil: Spitze sitzt auf dem Stößel, die Länge zeigt die Kraft (pfeil_je_n je 1 N)
    spitze = v.neu("Part::Cone", "V_Pfeilspitze", Radius1="0 mm", Radius2="1.3 * pfeil_d", Height="2.4 * pfeil_d")
    schaft = v.zylinder("V_Pfeilschaft", "pfeil_d", "max(1 mm; pfeil_je_n * kraft / 1 N - 2.4 * pfeil_d)")
    x, y = ort("teilung * <<Stellung>>.pfeil_nr", "<<Lage>>.T01_ze")
    z = "hoehe + taster_luft + <<Stellung>>.stoessel_l - <<Stellung>>.druck * taster_hub + (1 - <<Stellung>>.druck) * <<Stellung>>.abstand"
    verweis(b, "Pfeil_Spitze", spitze, "pfeil", x, y, z)
    verweis(b, "Pfeil_Schaft", schaft, "pfeil", x, y, z + " + 2.4 * pfeil_d")


# ------------------------------------------------------------------ Prüfen und Ausgeben
SICHTBAR = ("G02_Platine", "G03_Befestigung", "G04_Taster", "G05_LED", "G06_Elektronik", "G07_Hilfskoerper")


def teile(doc, mit_hilfe=True):
    """Alle sichtbaren Teile des Panels: Platine, Lochraster und jede Verknüpfung."""
    liste = [doc.Platine, doc.Lochraster]
    for g in SICHTBAR[1:] if mit_hilfe else SICHTBAR[1:-1]:
        liste += [o for o in doc.getObject(g).Group if o.TypeId == "App::Link"]
    return liste


def farbe(o):
    """Bestimmt den Farbschlüssel für die Darstellung eines Bauteils."""
    return {"Platine": "hartpapier", "Lochraster": "loch"}.get(o.Name) or o.Farbe


NUR_FEM = ("kraft", "last_taster", "netz", "e_modul", "e_faktor")
NUR_ANZEIGE = ("pfeil_je_n", "pfeil_d")
KENNUNG = {                                           # welche Maße in welche Ableitung eingehen
    "geometrie": [z[0] for z in MASSE if z[0] not in NUR_FEM + NUR_ANZEIGE],
    "lochstreifen": ["raster", "loch", "dicke", "e_modul"],
    "einfluss": ["laenge", "breite", "dicke", "loch", "raster", "spalten", "zeilen", "rand_x", "rand_y", "kopf_d", "mutter_sw", "bohrung", "teilung", "e_modul", "e_faktor"],
}
KENNUNG["fem"] = KENNUNG["einfluss"] + ["kraft", "last_taster", "netz"]
KENNUNG["ergebnisnetz"] = KENNUNG["fem"] + ["hoehe"]    # das Ergebnis in der FCStd liegt auf Höhe der Platte
KENNUNG["anzeige"] = [z[0] for z in MASSE if z[0] not in ("last_taster", "netz")]      # Netze, Film und Simulation


def kennung(doc, art="geometrie"):
    """Prüfsumme über die Maße, die in eine Ableitung eingehen. Gleiche Summe heißt: Die Datei passt zum Modell."""
    werte = {k: round(mass(doc, k), 6) for k in KENNUNG[art]}
    lagen = [z[0] for z in LAGE] if art in ("geometrie", "anzeige") else ["T01"] if art in ("einfluss", "fem", "ergebnisnetz") else []
    werte.update({f"{n}_{k}": round(float(getattr(doc.Lage, f"{n}_{k}")), 6) for n in lagen for k in ("sp", "ze")})
    return hashlib.sha256(json.dumps(werte, sort_keys=True).encode()).hexdigest()[:12]


def setze(doc, aendern, tabelle="Masse"):
    """Ändert Werte in einer Tabelle, z. B. {"dicke": "2 mm"}, und meldet Objekte, die danach fehlerhaft sind."""
    t = doc.getObject(tabelle)
    for kurz, wert in aendern.items():
        t.set(t.getCellFromAlias(kurz), f"={wert}")
    doc.recompute()
    kaputt = [o.Label for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    if kaputt:
        raise ValueError(f"{aendern}: fehlerhaft sind {kaputt}")


def aussehen(doc):
    """Farben und Sichtbarkeit in der Oberfläche; ohne Fenster geschieht nichts."""
    if not App.GuiUp:
        return
    zeigen = set(o.Name for o in teile(doc))
    for o in doc.Objects:
        vo = o.ViewObject
        if vo is None or o.isDerivedFrom("App::DocumentObjectGroup") or o.isDerivedFrom("Spreadsheet::Sheet"):
            continue
        vo.Visibility = o.Name in zeigen
    for o in teile(doc):
        m = App.Material()
        m.DiffuseColor = tuple(int(FARBEN[farbe(o)][i:i + 2], 16) / 255 for i in (1, 3, 5))
        if o.TypeId == "App::Link":
            o.ViewObject.OverrideMaterial = True
        o.ViewObject.ShapeAppearance = (m,)
    doc.Lochraster.ViewObject.DisplayMode = "Shaded"
    for name in ("Tisch", "Pfeil_Spitze", "Pfeil_Schaft"):
        doc.getObject(name).ViewObject.Visibility = False


def e_faktor_eintragen(doc, ordner):
    """Übernimmt das Ergebnis des Lochstreifens. Bricht ab, wenn es zu anderen Maßen gehört."""
    with open(os.path.join(ordner, "Lochstreifen.json"), encoding="utf-8") as f:
        d = json.load(f)
    if d["kennung"] != kennung(doc, "lochstreifen"):
        raise ValueError("Raster, Lochdurchmesser, Dicke oder E-Modul haben sich geändert: zuerst „bauen.py fem“ ausführen")
    if abs(mass(doc, "e_faktor") - d["e_faktor"]) > 1e-9:
        setze(doc, {"e_faktor": d["e_faktor"]})


def oeffne(ordner):
    """Öffnet das Modell. Ab hier ist die FCStd die Quelle, das Bauskript wird nicht mehr gebraucht."""
    doc = App.openDocument(os.path.join(ordner, NAME + ".FCStd"))
    for o in doc.Objects:                                                # alle Ausdrücke neu auswerten, nicht nur geänderte
        if o.isDerivedFrom("Part::Feature") or o.TypeId == "App::Link":
            o.touch()
    doc.recompute()
    kaputt = [o.Label for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    if kaputt:
        raise ValueError(f"Fehlerhafte Objekte im Modell: {kaputt}")
    return doc


def baue():
    """Legt das Modell neu an. Nur für den ersten Aufbau, siehe bauen.py neu."""
    doc = App.newDocument(NAME)
    doc.Label = NAME
    tabellen(doc)
    platine(doc)
    v = befestigung(doc)
    bauteile(doc, v)
    hilfskoerper(doc, v)
    doc.recompute()
    aussehen(doc)
    return doc
