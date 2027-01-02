# -*- coding: utf-8 -*-
"""Generic floor-standing cast-iron hot-water boiler (no specific model; the
house's existing boiler, about 80,000 Btu/h until the nameplate is read):
a 20 in wide, 30 in deep, 36 in tall jacket, a draft hood on top and a 5 in
vent connector that rises and runs straight back (-Y) into the chimney behind
it, 1 1/4 in supply and return stubs on top, a circulator on the return, the
30 psi relief valve with its discharge to 6 in off the floor, and the gas
inlet on the left (-X) side.

Library convention: origin at the back-left-bottom corner, +X width, +Y depth
with the FRONT (burner door, gauge) at +Y, +Z up, bottom on Z=0. The vent runs
VENT_BACK mm behind the back face (into the chimney when the back is set
against it).

Builds loose Part::Feature solids inside an App::Part named 'Part'. Run with
the offscreen GUI so colors and GuiDocument.xml are saved (see CLAUDE.md):
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD build_boiler.py
"""
import os
import FreeCAD as App, Part

IN = 25.4
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, "Boiler-CastIron.FCStd")
V = App.Vector

W, DEP, H = 20 * IN, 30 * IN, 36 * IN
VENT_D = 5 * IN
VENT_Z = 2050.0          # vent connector centerline (local), under the joists
VENT_BACK = 140.0
PIPE_R = 0.83 * IN       # 1 1/4 in steel, outside radius


def build(doc):
    for n in [o.Name for o in doc.Objects]:
        if doc.getObject(n) is not None:
            doc.removeObject(n)
    part = doc.addObject("App::Part", "Part")
    part.Label = "Boiler_CastIron"
    solids = []

    def add(name, shape, color):
        f = doc.addObject("Part::Feature", name)
        f.Shape = shape
        part.addObject(f)
        solids.append((f, color))

    jacket = (0.55, 0.16, 0.14)
    dark = (0.20, 0.20, 0.22)
    flue = (0.55, 0.56, 0.58)
    iron = (0.30, 0.31, 0.33)
    brass = (0.72, 0.58, 0.25)
    pump = (0.15, 0.35, 0.60)

    add("Jacket", Part.makeBox(W, DEP, H), jacket)
    add("TopPanel", Part.makeBox(W - 20, DEP - 20, 12, V(10, 10, H)), jacket)
    add("BurnerDoor", Part.makeBox(W - 80, 8, 260, V(40, DEP, 40)), dark)
    add("Gauge", Part.makeCylinder(45, 25, V(W / 2, DEP, H - 180), V(0, 1, 0)), brass)
    # draft hood on the top toward the back, vent up and straight back into the chimney
    hx, hy = W / 2, 200.0
    add("DraftHood", Part.makeBox(300, 260, 180, V(hx - 150, hy - 130, H + 12)), flue)
    r = VENT_D / 2
    add("VentRiser", Part.makeCylinder(r, VENT_Z - (H + 192) + r, V(hx, hy, H + 192)), flue)
    add("VentRun", Part.makeCylinder(r, hy + VENT_BACK, V(hx, hy, VENT_Z), V(0, -1, 0)), flue)
    add("VentElbow", Part.makeSphere(r, V(hx, hy, VENT_Z)), flue)
    # supply and return stubs on top, toward the front; circulator on the return
    sx, rx, py = 120.0, W - 120.0, DEP - 180.0
    add("SupplyStub", Part.makeCylinder(PIPE_R, 450, V(sx, py, H + 12)), iron)
    add("ReturnStub", Part.makeCylinder(PIPE_R, 450, V(rx, py, H + 12)), iron)
    add("Circulator", Part.makeCylinder(70, 140, V(rx - 70, py, H + 220), V(1, 0, 0)), pump)
    add("CirculatorMotor", Part.makeBox(110, 110, 110, V(rx - 55, py - 55 + 75, H + 235)), pump)
    # relief valve on the supply, discharge down the side to 6 in off the floor
    add("ReliefValve", Part.makeBox(50, 60, 70, V(sx - 25 - 60, py - 30, H + 150)), brass)
    add("ReliefDischarge", Part.makeCylinder(0.44 * IN, H + 150 - 150, V(sx - 85, py, 150)), iron)
    # gas inlet on the left (north) side, toward the front
    add("GasInlet", Part.makeCylinder(0.42 * IN, 60, V(0, DEP - 150, 0.35 * H), V(-1, 0, 0)), dark)
    add("JBox", Part.makeBox(30, 100, 100, V(W, 200, 0.70 * H)), dark)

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
        doc = App.newDocument("Boiler_CastIron")
    part = build(doc)
    doc.saveAs(OUT)
    shapes = [o.Shape for o in part.Group]
    Part.makeCompound(shapes).exportStep(os.path.join(D, "Boiler-CastIron.step"))
    with open(os.path.join(D, "build_report.txt"), "w") as rr:
        rr.write("bbox %s\nGuiUp %s\n" % (part.Shape.BoundBox, App.GuiUp))
