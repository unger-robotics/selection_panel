"""Setzt die Kraftsimulation zu einer einzigen HTML-Datei zusammen, die ohne Internet läuft.

Aufruf über bauen.py simulation. Die Geometrie kommt aus Quellen/netze.json, Durchbiegung und Lagerkräfte aus
FEM/Einflussfelder.json. Beide stammen aus Selection-Panel.FCStd. Aussehen und Ablauf stehen in Vorlagen/simulation.html.
"""
import json
import os
from pathlib import Path

HIER = Path(__file__).resolve().parent
ZIEL = Path(os.environ.get("PANEL", HIER.parent))

netze = json.loads((ZIEL / "Quellen" / "netze.json").read_text(encoding="utf-8"))
einfluss = json.loads((ZIEL / "FEM" / "Einflussfelder.json").read_text(encoding="utf-8"))
if einfluss["kennung"] != netze["kennung_einfluss"]:
    raise SystemExit("Einflussfelder.json gehört zu anderen Maßen: zuerst „bauen.py fem modell“ ausführen")
seite = (HIER / "Vorlagen" / "simulation.html").read_text(encoding="utf-8")
teile = {"/*THREE*/": (HIER / "Vorlagen" / "three-buendel.min.js").read_text(encoding="utf-8"),
         "/*NETZE*/": json.dumps(netze, ensure_ascii=False, separators=(",", ":")), "/*EINFLUSS*/": json.dumps(einfluss, ensure_ascii=False, separators=(",", ":"))}
for marke, inhalt in teile.items():
    if seite.count(marke) != 1 or "</script" in inhalt:
        raise SystemExit(f"{marke} lässt sich nicht einsetzen")
    seite = seite.replace(marke, inhalt)
(ZIEL / "Simulation").mkdir(exist_ok=True)
(ZIEL / "Simulation" / "Selection-Panel-Simulation.html").write_text(seite, encoding="utf-8")
