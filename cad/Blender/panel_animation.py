"""Baut Selection-Panel.blend aus dem FreeCAD-Modell und rendert den Film.

Einfachster Weg: Selection-Panel.blend öffnen und die Leertaste drücken.
Neu bauen:  blender --background --factory-startup --python panel_animation.py -- film
Oder in Blender: Reiter „Scripting“ > diese Datei öffnen > Run Script (baut nur die Szene).

Gelesen werden nur ../Quellen/netze.json (Geometrie) und ../FEM/Einflussfelder.json (Durchbiegung), beide
aus dem FreeCAD-Modell. Hier kommen nur Oberflächen, Licht, Kamera, Schrift und Zeitablauf dazu.

Ablauf: Rundblick, drei Tasterdrücke in wahrer Größe (die gewählte LED bleibt an, wie in der Firmware
mit LATCH_SELECTION), danach die Durchbiegung am weichsten Taster aus der Nähe, ebenfalls in wahrer Größe.
"""
import json
import os
import subprocess
import sys
import tempfile
from math import atan, radians
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

try:
    HIER = Path(__file__).resolve().parent
except NameError:
    HIER = Path(bpy.path.abspath("//"))
CAD = Path(os.environ.get("PANEL", HIER.parent))      # anderer Ordner nur für den Test an einer Kopie
AUS = CAD / "Blender"
D = json.loads((CAD / "Quellen" / "netze.json").read_text(encoding="utf-8"))
E = json.loads((CAD / "FEM" / "Einflussfelder.json").read_text(encoding="utf-8"))
if E["kennung"] != D["kennung_einfluss"]:
    raise SystemExit("Einflussfelder.json gehört zu anderen Maßen: zuerst „bauen.py fem modell“ ausführen")
M = D["masse"]
MM = 0.01                                             # 1 mm = 0,01 Blender-Einheiten
BILDRATE, LAGERUNG = 24, "drehbar"
UEBERHOEHT = 1                                        # 1 = wahre Größe; 10 macht die Durchbiegung deutlich sichtbar
DRUECKE = (3, 7, 10)                                  # Taster im ersten Teil
WEICH = max(E["faelle"][LAGERUNG], key=lambda f: f["je_N"]["taster_mm"])["taster"]
NAME = "Selection-Panel"


# ------------------------------------------------------------------ Durchbiegung aus der FEM
def feld(taster):
    """Liefert w(x, y) in mm bei der Last kraft und die Neigungen dw/dx, dw/dy."""
    f = E["faelle"][LAGERUNG][taster - 1]["feld_mm"]
    nx, ny = E["gitter"]
    laenge, breite, kraft = M["laenge"], M["breite"], M["kraft"]

    def w(x, y):
        u, v = min(max(x / laenge, 0), 1) * (nx - 1), min(max(y / breite, 0), 1) * (ny - 1)
        i, j = min(int(u), nx - 2), min(int(v), ny - 2)
        a, b = u - i, v - j
        return kraft * ((1 - b) * ((1 - a) * f[j][i] + a * f[j][i + 1]) + b * ((1 - a) * f[j + 1][i] + a * f[j + 1][i + 1]))

    def neigung(x, y, h=3.0):
        return (w(x + h, y) - w(x - h, y)) / (2 * h), (w(x, y + h) - w(x, y - h)) / (2 * h)
    return w, neigung


def lage_gebogen(ort, w, neigung, faktor):
    """Lage und Drehung eines Teils, das der Platte an seiner Stelle folgt. Drehpunkt ist die Plattenoberseite."""
    x, y, z = ort
    nx, ny = neigung(x, y)
    dreh = Euler((-atan(ny * faktor), atan(nx * faktor), 0))
    fuss = Vector((x, y, M["hoehe"]))
    p = fuss + dreh.to_matrix() @ (Vector(ort) - fuss) - Vector((0, 0, w(x, y) * faktor))
    return p * MM, dreh


# ------------------------------------------------------------------ Werkstoffe und Netze
def linear(hexwert):
    """Rechnet eine Hex-Farbe aus sRGB in lineare Farbwerte für Blender um."""
    werte = [int(hexwert[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [w / 12.92 if w <= 0.04045 else ((w + 0.055) / 1.055) ** 2.4 for w in werte] + [1.0]


def prinzip(m):
    """Findet den Principled-BSDF-Knoten eines Materials."""
    return next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")


def werkstoff(name, farbe, metall=0.0, rauheit=0.45, **mehr):
    """Erzeugt ein Blender-Material und setzt die Eigenschaften des Shaders."""
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    b = prinzip(m)
    for k, v in {"Base Color": linear(farbe), "Metallic": metall, "Roughness": rauheit, **mehr}.items():
        b.inputs[k].default_value = v
    return m


ART = {"stahl": (1.0, 0.3), "metall": (0.9, 0.38), "schirm": (0.85, 0.32), "gold": (1.0, 0.3), "schwarz": (0.0, 0.5), "hartpapier": (0.0, 0.42), "pfeil": (0.0, 0.4), "blau": (0.0, 0.35)}


def werkstoffe():
    """Erstellt die Materialien des Panels und die Holzmaserung des Tisches."""
    aus = {n: werkstoff(n, h, *ART.get(n, (0.0, 0.45))) for n, h in D["farben"].items() if not n.startswith("led_")}
    holz = aus["tisch"]
    nt, b = holz.node_tree, prinzip(holz)
    maser, rampe, koord, skal = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeTexCoord", "ShaderNodeMapping"))
    maser.inputs["Scale"].default_value, maser.inputs["Detail"].default_value = 1.4, 6.0
    skal.inputs["Scale"].default_value = (0.35, 7.0, 1)
    rampe.color_ramp.elements[0].position, rampe.color_ramp.elements[1].position = 0.3, 0.72
    rampe.color_ramp.elements[0].color, rampe.color_ramp.elements[1].color = linear("#8F6238"), linear("#B98A55")
    nt.links.new(koord.outputs["Object"], skal.inputs["Vector"])
    nt.links.new(skal.outputs["Vector"], maser.inputs["Vector"])
    nt.links.new(maser.outputs["Fac"] if "Fac" in maser.outputs else maser.outputs[0], rampe.inputs["Fac"])
    nt.links.new(rampe.outputs["Color"], b.inputs["Base Color"])
    return aus


def netz(name, q, versatz=((0, 0, 0),)):
    """Blender-Netz aus netze.json, wahlweise mehrfach versetzt (für die Rasterlöcher)."""
    n = bpy.data.meshes.new(name)
    p, t = q["p"], q["i"]
    k = len(p) // 3
    punkte = [((p[i] + vx) * MM, (p[i + 1] + vy) * MM, (p[i + 2] + vz) * MM) for vx, vy, vz in versatz for i in range(0, len(p), 3)]
    flaechen = [(t[i] + v * k, t[i + 1] + v * k, t[i + 2] + v * k) for v in range(len(versatz)) for i in range(0, len(t), 3)]
    n.from_pydata(punkte, [], flaechen)
    n.update()
    n.polygons.foreach_set("use_smooth", [True] * len(n.polygons))
    n.set_sharp_from_angle(angle=radians(35))
    return n


def objekt(name, daten, sammlung, ort=(0, 0, 0)):
    """Legt ein Objekt an und verknüpft es mit der Sammlung."""
    o = bpy.data.objects.new(name, daten)
    sammlung.objects.link(o)
    o.location = [c * MM for c in ort]
    return o


# ------------------------------------------------------------------ Aufbau
def teile_platte(n):
    """Unterteilt die Platte im Rasterabstand. Ohne Punkte am Rand blieben die Kanten beim Biegen gerade."""
    b = bmesh.new()
    b.from_mesh(n)
    for achse, rand, zahl in ((0, M["rand_x"], M["spalten"]), (1, M["rand_y"], M["zeilen"])):
        for k in range(int(zahl) - 1):
            ort, normale = [0, 0, 0], [0, 0, 0]
            ort[achse], normale[achse] = (rand + (k + 0.5) * M["raster"]) * MM, 1
            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=ort, plane_no=normale)
    b.to_mesh(n)
    b.free()


def lochplatte(szene_samml, mat):
    """Zieht die 2414 Rasterlöcher des Modells von der Platte ab."""
    platte = objekt("Platine", netz("Platine", D["netze"]["Platine"]), szene_samml)
    r = D["raster"]
    teile_platte(platte.data)
    loch = objekt("Raster", netz("Raster", D["netze"][r["netz"]], [(x, y, r["z"]) for x, y in r["orte"]]), szene_samml)
    b = platte.modifiers.new("Lochraster", "BOOLEAN")
    b.operation, b.object, b.solver = "DIFFERENCE", loch, "MANIFOLD"
    dg = bpy.context.evaluated_depsgraph_get()
    fertig = bpy.data.meshes.new_from_object(platte.evaluated_get(dg))
    platte.modifiers.clear()
    platte.data = fertig
    bpy.data.objects.remove(loch)
    if len(fertig.vertices) < 20 * len(r["orte"]):
        raise RuntimeError("Lochraster wurde nicht abgezogen")
    if sum(abs(v.co.y) < 1e-6 for v in fertig.vertices) < M["spalten"]:
        raise RuntimeError("Vorderkante hat zu wenige Punkte für die Biegung")
    fertig.materials.clear()
    fertig.materials.append(mat)
    fertig.set_sharp_from_angle(angle=radians(35))
    return platte


def baue():
    """Erzeugt die Szene aus den Bauteilen und Netzen des FreeCAD-Modells."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sz = bpy.context.scene
    sz.name = NAME
    samml = {}
    for g in dict.fromkeys(t["gruppe"] for t in D["teile"]):
        samml[g] = bpy.data.collections.new(g)
        sz.collection.children.link(samml[g])
    mats, netze, teile = werkstoffe(), {}, {}
    for t in D["teile"]:
        if t["name"] == "Platine":
            teile["Platine"] = (lochplatte(samml["Platine"], mats["hartpapier"]), t)
            continue
        if t["netz"] not in netze:
            netze[t["netz"]] = netz(t["netz"], D["netze"][t["netz"]])
            netze[t["netz"]].materials.append(None)
        o = objekt(t["name"], netze[t["netz"]], samml[t["gruppe"]], t["ort"])
        o.material_slots[0].link = "OBJECT"           # gleiches Netz, eigene Farbe
        if t["farbe"].startswith("led_"):
            klar = t["farbe"] == "led_klar"
            m = werkstoff(t["name"], D["farben"][t["farbe"]], 0.0, 0.18, **{"Transmission Weight": 0.75 if klar else 0.45, "Emission Color": linear("#DDEBFF" if klar else D["farben"][t["farbe"]]), "Emission Strength": 0.0})
            o.material_slots[0].material = m
        else:
            o.material_slots[0].material = mats[t["farbe"]]
        teile[t["name"]] = (o, t)
    return sz, teile


# ------------------------------------------------------------------ Bewegung
def zeitplan():
    """Liste der Drücke: (Taster, Bild Aufsetzen, Bild Schaltpunkt, Bild Loslassen, Bild oben, Überhöhung)."""
    plan, b = [], 60
    for n in DRUECKE:
        plan.append((n, b + 14, b + 18, b + 30, b + 38, 1))
        b += 46
    b += 22                                           # Kamerafahrt zur Nahansicht
    plan.append((WEICH, b + 14, b + 32, b + 66, b + 80, UEBERHOEHT))
    return plan, b, b + 92


def schluessel(o, pfad, bild, wert):
    """Speichert den Wert einer Eigenschaft als Schlüsselbild."""
    setattr(o, pfad, wert)
    o.keyframe_insert(pfad, frame=bild)


def zeige_pfeil(spitze, schaft, bild, an):
    """Blendet Pfeilspitze und Schaft im selben Bild ein oder aus."""
    for o in (spitze, schaft):
        schluessel(o, "hide_render", bild, not an)
        schluessel(o, "hide_viewport", bild, not an)


def bewege(sz, teile):
    """Animiert Stößel, LEDs, Kraftpfeil und die Durchbiegung der Platine."""
    plan, nah, ende = zeitplan()
    hub, abstand = M["taster_hub"], 15.0
    taster = {t["nr"]: t for t in D["taster"]}
    platte = teile["Platine"][0]
    platte.shape_key_add(name="Ruhe")
    # Kraftpfeil: Spitze und Schaft hängen an einem Punkt, der auf dem Stößel sitzt. Der Schaft wächst mit der Kraft.
    (spitze, ts), (schaft, tk) = teile["Pfeil_Spitze"], teile["Pfeil_Schaft"]
    pfeil = objekt("Kraftpfeil", None, sz.collection)
    for o, hoch in ((spitze, 0), (schaft, tk["ort"][2] - ts["ort"][2])):
        o.parent, o.location = pfeil, (0, 0, hoch * MM)
    beweglich = [(o, t) for o, t in teile.values() if t["gruppe"] != "Hilfskoerper" and t["name"] != "Platine"]
    for o, t in beweglich:
        schluessel(o, "location", 1, o.location.copy())
        schluessel(o, "rotation_euler", 1, (0, 0, 0))
    zeige_pfeil(spitze, schaft, 1, False)
    for n, auf, schalt, los, oben, faktor in plan:
        w, neigung = feld(n)
        # Platte: ein Formschlüssel je Druck, Verschiebung aus dem FEM-Feld
        k = platte.shape_key_add(name=f"Druck auf {n:02d}, {faktor}-fach")
        for v, z in zip(platte.data.vertices, k.data):
            z.co = v.co - Vector((0, 0, w(v.co.x / MM, v.co.y / MM) * faktor * MM))
        for bild, wert in ((1, 0), (auf, 0), (schalt, 1), (los, 1), (oben, 0)):
            schluessel(k, "value", bild, wert)
        for o, t in beweglich:
            ruhe, ort = Vector(t["ort"]) * MM, list(t["ort"])
            p, r = lage_gebogen(ort, w, neigung, faktor)
            if t["name"] == f"T{n:02d}_Stoessel":
                p = p - Vector((0, 0, hub * MM))
            if (p - ruhe).length < 1e-6 and max(map(abs, r)) < 1e-5:
                continue
            for bild, pos, dreh in ((auf, ruhe, (0, 0, 0)), (schalt, p, r), (los, p, r), (oben, ruhe, (0, 0, 0))):
                schluessel(o, "location", bild, pos)
                schluessel(o, "rotation_euler", bild, dreh)
        x, y, z = taster[n]["x"], taster[n]["y"], taster[n]["stoessel_z"]
        for bild, dz in ((auf - 8, abstand), (auf, 0), (schalt, -hub - w(x, y) * faktor), (los, -hub - w(x, y) * faktor), (oben, abstand)):
            schluessel(pfeil, "location", bild, Vector((x, y, z + dz)) * MM)
        for bild, laenge in ((auf - 8, 0.25), (auf, 0.25), (schalt, 1), (los, 1), (oben - 3, 0.25)):
            schluessel(schaft, "scale", bild, (1, 1, laenge))
        zeige_pfeil(spitze, schaft, auf - 8, True)
        zeige_pfeil(spitze, schaft, oben + 1, False)
    # LEDs: genau eine leuchtet, sie bleibt bis zum nächsten Druck an
    schalten = [(n, schalt + 1) for n, _, schalt, _, _, _ in plan]         # 30 ms Entprellen sind bei 24 Bildern/s ein Bild
    for n in {n for n, _ in schalten}:
        o = teile[f"LED{n:02d}_Koerper"][0]
        e = prinzip(o.material_slots[0].material).inputs["Emission Strength"]
        licht = bpy.data.lights.new(f"Licht LED{n:02d}", "POINT")
        licht.color, licht.shadow_soft_size = linear(D["farben"][teile[f"LED{n:02d}_Koerper"][1]["farbe"]])[:3], 0.03
        lo = objekt(licht.name, licht, sz.collection, (0, 0, 12))
        lo.parent = o
        for i, (m, bild) in enumerate(schalten):
            an = m == n
            for b, wert in ((1, 0.0),) * (i == 0) + ((bild, float(an)),):
                e.default_value, licht.energy = 7.0 * wert, 0.16 * wert
                e.keyframe_insert("default_value", frame=b)
                licht.keyframe_insert("energy", frame=b)
        for ad in (o.material_slots[0].material.node_tree.animation_data, licht.animation_data):
            for kurve in kurven(ad.action):
                for p in kurve.keyframe_points:
                    p.interpolation = "CONSTANT"
    sz.frame_start, sz.frame_end = 1, ende
    return plan, nah, ende


def kurven(aktion):
    """Liest die Animationskurven für die jeweilige Blender-Version."""
    if hasattr(aktion, "layers") and len(aktion.layers):
        return [k for e in aktion.layers for s in e.strips for b in s.channelbags for k in b.fcurves]
    return aktion.fcurves


# ------------------------------------------------------------------ Kamera, Licht, Schrift
def blicke(sz, plan, nah, ende):
    """Richtet Kamera, Beleuchtung und Beschriftung für beide Ansichten ein."""
    mitte = Vector((M["laenge"] / 2, M["breite"] / 2, M["hoehe"]))
    ziel = objekt("Blickpunkt", None, sz.collection, mitte)
    kam = objekt("Kamera", bpy.data.cameras.new("Kamera"), sz.collection)
    kam.data.lens = 50
    v = kam.constraints.new("TRACK_TO")
    v.target, v.track_axis, v.up_axis = ziel, "TRACK_NEGATIVE_Z", "UP_Y"
    sz.camera = kam
    wx = next(t for t in D["taster"] if t["nr"] == WEICH)
    # Die Kamera steht bei den ersten Drücken links vorn, dann bleibt die leuchtende LED neben dem Pfeil frei.
    wege = [(1, (-190, -120, 230), mitte - Vector((0, 0, 8))), (56, (-105, -185, 180), mitte - Vector((0, 8, 0))), (nah - 22, (-60, -200, 165), mitte - Vector((-14, 8, 0))),
            (nah + 6, (mitte.x - 40, -255, 66), Vector((mitte.x, 20, 29))), (ende, (mitte.x - 56, -250, 62), Vector((mitte.x, 20, 29)))]
    for bild, ort, auf in wege:
        schluessel(kam, "location", bild, Vector(ort) * MM)
        schluessel(ziel, "location", bild, auf * MM)
    for name, wo, watt, gross in (("Licht Fenster", (-160, 260, 420), 210, 2.6), ("Licht vorn", (330, -260, 330), 110, 2.2), ("Licht links", (-300, -160, 240), 60, 2.0)):
        l = bpy.data.lights.new(name, "AREA")
        l.energy, l.size = watt, gross
        o = objekt(name, l, sz.collection, wo)
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = ziel, "TRACK_NEGATIVE_Z", "UP_Y"
    welt = bpy.data.worlds.new("Raumlicht")
    if welt.node_tree is None:
        welt.use_nodes = True
    h = next(k for k in welt.node_tree.nodes if k.type == "BACKGROUND")
    h.inputs["Color"].default_value, h.inputs["Strength"].default_value = linear("#DCE4EC"), 0.9
    sz.world = welt
    w_mm = E["faelle"][LAGERUNG][WEICH - 1]["je_N"]["taster_mm"] * M["kraft"]
    komma = lambda z, n: f"{z:.{n}f}".replace(".", ",")
    schrift = [(1, nah - 1, "Selection Panel · Prototyp mit 10 Kanälen"),
               (nah, ende, f"Taster {WEICH}, {komma(M['kraft'], 1)} N: Platine gibt {komma(w_mm, 1)} mm nach · " + ("wahre Größe" if UEBERHOEHT == 1 else f"Bild {UEBERHOEHT}-fach überhöht"))]
    mat = werkstoff("Schrift", "#FFFFFF", 0.0, 1.0, **{"Emission Color": (1, 1, 1, 1), "Emission Strength": 1.0})
    for von, bis, text in schrift:
        c = bpy.data.curves.new("Schrift", "FONT")
        c.body, c.size, c.align_x = text, 0.0165, "CENTER"
        c.materials.append(mat)
        o = objekt("Schrift " + text[:16], c, sz.collection)
        o.parent, o.location = kam, (0, -0.178, -1.0)                     # vor der Kamera, unterer Bildrand
        for bild, weg in ((1, von > 1), (von, False), (bis + 1, True)):
            schluessel(o, "hide_render", bild, weg)
            schluessel(o, "hide_viewport", bild, weg)


def ausgabe(sz):
    """Stellt Auflösung, Bildrate, Filmformat und Ausgabepfad ein."""
    r = sz.render
    for motor in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            r.engine = motor
            break
        except TypeError:
            continue
    if hasattr(sz.eevee, "taa_render_samples"):
        sz.eevee.taa_render_samples = 32
    r.fps, r.resolution_x, r.resolution_y = BILDRATE, 1280, 720
    sz.view_settings.view_transform = "AgX"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
    r.filepath = f"//{NAME}-Film.mp4"
    sz["kennung"] = D["kennung"]                                          # Stand des FreeCAD-Modells


def rendere(anfang, ende, schritt, ordner):
    """Rendert Einzelbilder. Mehrere Aufrufe mit verschobenem Anfang teilen sich den Film."""
    sz = bpy.context.scene
    r = sz.render
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 95
    for b in range(anfang, ende + 1, schritt):
        sz.frame_set(b)
        r.filepath = str(Path(ordner) / f"b{b:04d}.jpg")
        bpy.ops.render.render(write_still=True)


def alles():
    """Baut und speichert die animierte Szene und liefert die letzte Bildnummer."""
    sz, teile = baue()
    plan, nah, ende = bewege(sz, teile)
    blicke(sz, plan, nah, ende)
    ausgabe(sz)
    sz.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(AUS / f"{NAME}.blend"), compress=True)
    print(f"Szene: {len(bpy.data.objects)} Objekte, {ende} Bilder, weichster Taster {WEICH}", flush=True)
    return ende


def film(ende, gleichzeitig=3):
    """Verteilt die Bilder auf mehrere Blender-Prozesse und fügt sie mit ffmpeg zusammen."""
    with tempfile.TemporaryDirectory() as t:
        ps = [subprocess.Popen([bpy.app.binary_path, "--background", str(AUS / f"{NAME}.blend"), "--python", str(HIER / "panel_animation.py"), "--", "bilder", str(1 + i), str(ende), str(gleichzeitig), t],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for i in range(gleichzeitig)]
        for p in ps:
            p.wait()
        fehlt = [b for b in range(1, ende + 1) if not (Path(t) / f"b{b:04d}.jpg").exists()]
        if fehlt:
            raise RuntimeError(f"Bilder fehlen: {fehlt[:5]} …")
        subprocess.run([os.environ.get("FFMPEG_BIN", "/opt/homebrew/bin/ffmpeg"), "-v", "error", "-y", "-framerate", str(BILDRATE), "-i", f"{t}/b%04d.jpg", "-c:v", "libx264",
                        "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(AUS / f"{NAME}-Film.mp4")], check=True)


argumente = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if argumente[:1] == ["bilder"]:
    rendere(*map(int, argumente[1:4]), argumente[4])
else:
    letztes = alles()
    if argumente[:1] == ["film"]:
        film(letztes)
