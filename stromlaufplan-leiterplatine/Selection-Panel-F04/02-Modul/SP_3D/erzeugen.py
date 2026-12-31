"""Eigene Hüllkörper für KiCad. Mit der FreeCAD-Python-Umgebung ausführen.

Alle Maße in mm. Nullpunkt ist das Zentrum von Pad 1, Y entgegengesetzt
zu KiCad. Maße siehe ../SP_THT.pretty und ../../Listen/Datenblaetter.md.
Vereinfachte, nominale Einbauräume, keine Hersteller- oder Fertigungsmodelle.
"""
import FreeCAD as App
import Part
from pathlib import Path

V = App.Vector
ROOT = Path(__file__).resolve().parent


def export(name, body, pins):
    target = ROOT / (name + ".step")
    model = Part.makeCompound([body, *pins])
    assert model.isValid()
    model.exportStep(str(target))
    target.write_bytes(b"\n".join(line.rstrip() for line in target.read_bytes().split(b"\n")))
    assert Part.read(str(target)).isValid()


def socket(n=7, pitch=2.54, width=2.5, height=8.5):
    body = Part.makeBox(width, pitch*(n-1)+3.04, height,
                        V(-width/2, -pitch*(n-1)-1.52, 0))
    pins = []
    for i in range(n):
        body = body.cut(Part.makeBox(1, 1, 3.1, V(-0.5, -i*pitch-0.5, height-3)))
        pins.append(Part.makeBox(0.5, 0.5, 3.1, V(-0.25, -i*pitch-0.25, -3.1)))
    export("MPE_094-1-007", body, pins)


def header(rows=5, pitch=2.54, height=8.9):
    span = (rows-1)*pitch
    body = Part.makeBox(8.9, span+11.68, height, V(-3.18, -span-5.84, 0))
    body = body.cut(Part.makeBox(6.5, span+7.82, height, V(-1.98, -span-3.91, 2)))
    body = body.cut(Part.makeBox(1.6, 4.5, height, V(-3.3, -span/2-2.25, 2)))
    pins = []
    for row in range(rows):
        for x in (0, pitch):
            for z, length in ((-2.9, 2.9), (2, 6)):
                pins.append(Part.makeBox(0.64, 0.64, length, V(x-0.32, -row*pitch-0.32, z)))
    export("HAN_510_6324", body, pins)


def capacitor(pitch=2.5, length=5, width=2.5, height=6):
    body = Part.makeBox(length, width, height-1, V((pitch-length)/2, -width/2, 1))
    pins = [Part.makeCylinder(0.25, 4.6, V(x, 0, -3.6)) for x in (0, pitch)]
    export("C_Murata_RDE", body, pins)


if __name__ == "__main__":
    socket()
    header()
    capacitor()
