# -*- coding: utf-8 -*-
"""Generic wall-hung gas condensing boiler (mod-con), the new boiler in the
heating plan: about 110,000 Btu/h input (about 100,000 output), 95 % AFUE,
10:1 turndown, outdoor reset. No specific model: sized like the common
17.5 in wide, 15 in deep, 30 in tall cabinets (Lochinvar Noble, Navien NHB,
Weil-McLain ECO Tec and similar).

Hung on a plywood backer on the wall behind it, with its bottom 36 in off the
floor. Sealed combustion: a 3 in polypropylene exhaust and a 3 in PVC intake
leave the top, rise to VENT_Z and run straight back (-Y) VENT_BACK mm into the
chimney behind it, where they go up a listed liner in the old boiler flue.
1 in supply and return, the 3/4 in gas inlet and the 30 psi relief valve drop
from the bottom; the condensate runs down to a neutralizer on the floor.

Library convention: origin at the back-left-bottom corner of the footprint,
+X width, +Y depth with the FRONT at +Y, +Z up, Z=0 on the floor.

Run with the offscreen GUI so colors and GuiDocument.xml are saved (CLAUDE.md):
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD build_boiler.py
"""
import os
import FreeCAD as App, Part

IN = 25.4
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, "Boiler-Condensing.FCStd")
V = App.Vector

W, DEP, H = 17.5 * IN, 15 * IN, 30 * IN
MOUNT = 36 * IN          # cabinet bottom above the floor
BACKER = 0.75 * IN
VENT_R = 1.75 * IN       # 3 in pipe, outside radius
VENT_Z = 2050.0          # vent centerline, under the joists
VENT_BACK = 140.0
PIPE_R = 0.56 * IN       # 1 in copper/PEX, outside radius


def build(doc):
    for n in [o.Name for o in doc.Objects]:
        if doc.getObject(n) is not None:
            doc.removeObject(n)
    part = doc.addObject("App::Part", "Part")
    part.Label = "Boiler_Condensing"
    solids = []

    def add(name, shape, color):
        f = doc.addObject("Part::Feature", name)
        f.Shape = shape
        part.addObject(f)
        solids.append((f, color))

    white = (0.93, 0.93, 0.92)
    dark = (0.20, 0.20, 0.22)
    wood = (0.76, 0.62, 0.42)
    pvc = (0.96, 0.96, 0.96)
    pp = (0.55, 0.56, 0.58)
    cu = (0.72, 0.45, 0.30)
    brass = (0.72, 0.58, 0.25)
    gas = (0.85, 0.70, 0.15)

    z0, y0 = MOUNT, BACKER
    add("Backer", Part.makeBox(W + 6 * IN, BACKER, H + 12 * IN, V(-3 * IN, 0, z0 - 6 * IN)), wood)
    add("Cabinet", Part.makeBox(W, DEP, H, V(0, y0, z0)), white)
    add("Display", Part.makeBox(150, 6, 90, V(W / 2 - 75, y0 + DEP, z0 + 0.25 * H)), dark)
    # exhaust (left) and intake (right) up from the top, then straight back into the chimney
    for name, x, col in (("Exhaust", W / 2 - 60, pp), ("Intake", W / 2 + 60, pvc)):
        yc = y0 + DEP / 2
        top = z0 + H
        add(name + "Riser", Part.makeCylinder(VENT_R, VENT_Z - top, V(x, yc, top)), col)
        add(name + "Elbow", Part.makeSphere(VENT_R, V(x, yc, VENT_Z)), col)
        add(name + "Run", Part.makeCylinder(VENT_R, yc + VENT_BACK, V(x, yc, VENT_Z), V(0, -1, 0)), col)
    # supply and return, gas, relief: down from the bottom
    yb = y0 + DEP - 90
    add("SupplyStub", Part.makeCylinder(PIPE_R, 300, V(70, yb, z0 - 300)), cu)
    add("ReturnStub", Part.makeCylinder(PIPE_R, 300, V(W - 70, yb, z0 - 300)), cu)
    add("GasInlet", Part.makeCylinder(0.53 * IN, 250, V(W / 2, yb, z0 - 250)), gas)
    add("ReliefValve", Part.makeBox(50, 60, 70, V(140 - 25, yb - 30, z0 - 160)), brass)
    add("ReliefDischarge", Part.makeCylinder(0.44 * IN, z0 - 160 - 150, V(140, yb, 150)), cu)
    # condensate trap down to a neutralizer on the floor (then to the floor drain)
    add("CondensateLine", Part.makeCylinder(0.53 * IN, z0 - 110, V(W / 2 + 90, y0 + 80, 110)), pvc)
    add("Neutralizer", Part.makeCylinder(2 * IN, 12 * IN, V(W / 2 - 60, y0 + 80, 60), V(1, 0, 0)), pvc)
    add("JBox", Part.makeBox(30, 100, 100, V(W, y0 + 60, z0 + 0.6 * H)), dark)

    if App.GuiUp:
        part.Visibility = True
        part.ViewObject.Visibility = True
        for f, c in solids:
            f.Visibility = True
            f.ViewObject.Visibility = True
            f.ViewObject.ShapeColor = c
    doc.recompute()
    return part


if __name__ == "__main__" or True:
    if os.path.exists(OUT):
        doc = App.openDocument(OUT)
    else:
        doc = App.newDocument("Boiler_Condensing")
    part = build(doc)
    doc.saveAs(OUT)
    shapes = [o.Shape for o in part.Group]
    Part.makeCompound(shapes).exportStep(os.path.join(D, "Boiler-Condensing.step"))
    with open(os.path.join(D, "build_report.txt"), "w") as rr:
        rr.write("bbox %s\nGuiUp %s\n" % (part.Shape.BoundBox, App.GuiUp))
