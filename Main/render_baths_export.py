# -*- coding: utf-8 -*-
"""Export triangles for the bathroom renders (run with freecadcmd; read-only).

Walls are drawn SOLID (finished-wall blocks built from build_mainframing.py's
WALLS + DOOR_RO tables, door openings cut to the RO head) instead of studs.
Adds the MainInterior fit-out, the toilets + tub, and the subfloor. Each view
is clipped by a box so the camera can see in. Writes Main/_render/<view>.npz;
render_baths.py (plain python3 + numpy + PIL) turns them into PNGs.
"""
import os, re
import numpy as np
import FreeCAD as App
import Part

IN = 25.4
R = "/home/joee/github/alieniron/home-cad/"
OUT = R + "Main/_render/"
os.makedirs(OUT, exist_ok=True)

# pull WALLS / DOOR_RO / RO_HEAD / WALL_HEIGHT out of the framing script
src = open(R + "Main/build_mainframing.py").read()
ns = {"IN": IN}
exec(src[src.index("STUD_W "):src.index("OUT = os.path")], ns)
WALLS, DOOR_RO, RO_HEAD, WH = ns["WALLS"], ns["DOOR_RO"], ns["RO_HEAD"], ns["WALL_HEIGHT"]
OX, OY, FZ = 335.5 * IN, 156.0 * IN, 12.7      # framing local -> Main-assembly coords

WALLC = (0.93, 0.92, 0.88)
EXTC = (0.86, 0.84, 0.80)
items = []
for name, o, c, lo, hi, t in WALLS:
    t *= IN
    if o == "V":
        x0, y0 = c * IN - t / 2 + OX, lo * IN + OY
        s = Part.makeBox(t, (hi - lo) * IN, WH, App.Vector(x0, y0, FZ))
    else:
        x0, y0 = lo * IN + OX, c * IN - t / 2 + OY
        s = Part.makeBox((hi - lo) * IN, t, WH, App.Vector(x0, y0, FZ))
    for a, b in DOOR_RO.get(name, ()):
        if o == "V":
            cut = Part.makeBox(t + 2, (b - a) * IN, RO_HEAD * IN, App.Vector(x0 - 1, a * IN + OY, FZ - 1))
        else:
            cut = Part.makeBox((b - a) * IN, t + 2, RO_HEAD * IN, App.Vector(a * IN + OX, y0 - 1, FZ - 1))
        s = s.cut(cut)
    items.append((name, s, EXTC if name.startswith("Ext") else WALLC))

FLOORC = (0.72, 0.62, 0.50)
items.append(("Floor", Part.makeBox(17043, 7925, 12.7), FLOORC))

COL = {"Door": (0.80, 0.70, 0.55), "Bifold": (0.80, 0.70, 0.55), "Top": (0.15, 0.15, 0.16),
       "Glass": (0.70, 0.85, 0.92), "Tile": (0.78, 0.80, 0.80), "Curb": (0.78, 0.80, 0.80),
       "Shower_Floor": (0.70, 0.72, 0.72), "Valve": (0.6, 0.6, 0.62), "Head": (0.6, 0.6, 0.62),
       "Drain": (0.5, 0.5, 0.5), "Soffit": (0.99, 0.97, 0.80)}
it = App.openDocument(R + "Main/MainInterior.FCStd")
for o in it.Objects:
    if o.TypeId != "Part::Feature":
        continue
    c = (1.0, 1.0, 1.0)
    for k, v in COL.items():
        if k in o.Name:
            c = v
    items.append((o.Name, o.Shape.copy(), c))

FIXC = (0.97, 0.97, 0.98)
for lib, base, rot in [("AS-Champion4", (5627.5, 6438.9), 0), ("AS-Champion4", (7340.5, 6337.3), 180),
                       ("Sterling-Medley-6030", (6545.0, 6344.6), 180)]:
    d = App.openDocument(R + "Library/%s/%s.FCStd" % (lib, lib))
    p = d.getObject("Part")
    sh = Part.makeCompound([g.Shape for g in p.Group if hasattr(g, "Shape") and not g.Shape.isNull()])
    sh.Placement = App.Placement(App.Vector(base[0], base[1], FZ), App.Rotation(App.Vector(0, 0, 1), rot))
    items.append((lib, sh, FIXC))

# view clip boxes (x0,x1,y0,y1,z0,z1)
VIEWS = {
    "overview": (3950, 7650, 4180, 7930, -1, 2490),
    "hall_bath": (4900, 7600, 3150, 5450, -1, 2490),
    "master_bath": (3950, 6300, 6340, 7650, -1, 2490),
}
for v, (x0, x1, y0, y1, z0, z1) in VIEWS.items():
    clip = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))
    P, C = [], []
    for name, s, c in items:
        if not s.BoundBox.intersect(clip.BoundBox):
            continue
        try:
            cs = s.common(clip)
        except Exception:
            continue
        if cs.isNull() or not cs.Faces:
            continue
        vs, fs = cs.tessellate(3.0)
        if not fs:
            continue
        V = np.array([[p.x, p.y, p.z] for p in vs])
        for f in fs:
            P.append(V[list(f)])
            C.append(c)
    np.savez(OUT + v + ".npz", P=np.array(P), C=np.array(C))
open(OUT + "export_done.txt", "w").write("ok %s\n" % list(VIEWS))
