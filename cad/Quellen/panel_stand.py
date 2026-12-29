"""Vergleicht die abgeleiteten Dateien mit den Maßen in Selection-Panel.FCStd. Aufruf über `python3 bauen.py stand`."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import panel_modell as pm  # noqa: E402

BEFEHL = {"FEM/Ergebnis.json": "modell", "FEM/": "fem", "Blender/": "film", "Simulation/": "simulation"}
ALLE = ["FEM/Lochstreifen.json", "FEM/Einflussfelder.json", "FEM/Netzstudie.json", "FEM/Ergebnis.json", "Selection-Panel-Zeichnung-A3.pdf", "Selection-Panel.step", "Quellen/netze.json",
        "Blender/Selection-Panel.blend", "Blender/Selection-Panel-Film.mp4", "Simulation/Selection-Panel-Simulation.html"]


def pruefe(ziel):
    """Liefert je Datei (Name, Zustand, Befehl) und für die FEM-Ergebnisse in der FCStd dasselbe."""
    doc = pm.oeffne(ziel)
    jetzt = {art: pm.kennung(doc, art) for art in pm.KENNUNG}
    pfad = os.path.join(ziel, "stand.json")
    stand = json.load(open(pfad, encoding="utf-8")) if os.path.exists(pfad) else {}
    aus = []
    for fall in ("fest", "drehbar"):
        an = doc.getObject(f"FEM_{fall}")
        aus.append((f"FCStd: Ergebnis FEM_{fall}", "fehlt" if not an else "aktuell" if an.Kennung == jetzt["ergebnisnetz"] else "veraltet", "modell"))
    for name in ALLE:
        datei, s = os.path.join(ziel, name), stand.get(name)
        if not os.path.exists(datei) or not s:
            z = "fehlt"
        elif s["kennung"] != jetzt[s["haengt_an"]]:
            z = "veraltet"
        else:
            with open(datei, "rb") as f:
                z = "aktuell" if hashlib.sha256(f.read()).hexdigest()[:16] == s["sha256"] else "von Hand geändert"
        aus.append((name, z, next((b for a, b in BEFEHL.items() if name.startswith(a)), "modell")))
    return aus


if os.environ.get("PANEL"):
    import traceback
    fehler = 0
    try:
        liste = pruefe(os.environ["PANEL"])
        print("---")
        for name, zustand, befehl in liste:
            print(f"{zustand:18} {name}" + ("" if zustand == "aktuell" else f"   -> python3 bauen.py {befehl}"))
    except Exception:
        traceback.print_exc()
        fehler = 1
    sys.stdout.flush()
    os._exit(fehler)
