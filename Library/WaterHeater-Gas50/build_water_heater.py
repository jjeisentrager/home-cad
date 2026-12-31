# -*- coding: utf-8 -*-
"""Generic 50-gallon atmospheric gas water heater (no specific model): 22 in
diameter, 60 in to the top of the jacket, a draft hood, and a 3 in vent connector
that rises and runs straight back (-Y) into the masonry behind the tank.

Library convention: origin at the back-left-bottom corner of the tank's bounding
square, +X width, +Y depth with the FRONT (gas valve, T&P side) at +Y, +Z up,
bottom on Z=0. The vent runs VENT_BACK mm behind the back of the tank.

Builds loose Part::Feature solids inside an App::Part named 'Part'. Run with the
offscreen GUI so colors and GuiDocument.xml are saved (see CLAUDE.md):
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD build_water_heater.py
"""
import os
import FreeCAD as App, Part

IN = 25.4
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, "WaterHeater-Gas50.FCStd")
V = App.Vector

DIA, H = 22 * IN, 60 * IN
VENT_D = 3 * IN
VENT_Z = 1900.0          # vent connector centerline height (local)
VENT_BACK = 140.0


def build(doc):
    for n in [o.Name for o in doc.Objects]:
        if doc.getObject(n) is not None:
            doc.removeObject(n)
    part = doc.addObject("App::Part", "Part")
    part.Label = "WaterHeater_Gas50"
    solids = []

    def add(name, shape, color):
        f = doc.addObject("Part::Feature", name)
        f.Shape = shape
        part.addObject(f)
        solids.append((f, color))

    jacket = (0.93, 0.93, 0.91)
    dark = (0.20, 0.20, 0.22)
    copper = (0.72, 0.45, 0.20)
    flue = (0.55, 0.56, 0.58)
    R = DIA / 2
    cx, cy = R, R

    add("Tank", Part.makeCylinder(R, H, V(cx, cy, 0)), jacket)
    add("TopCap", Part.makeCylinder(R - 15, 20, V(cx, cy, H)), jacket)
    # draft hood on the top center, then the vent up and straight back
    add("DraftHood", Part.makeCone(110, 50, 120, V(cx, cy, H + 20)), flue)
    r = VENT_D / 2
    add("VentRiser", Part.makeCylinder(r, VENT_Z - (H + 140) + r, V(cx, cy, H + 140)), flue)
    add("VentRun", Part.makeCylinder(r, cy + VENT_BACK, V(cx, cy, VENT_Z), V(0, -1, 0)), flue)
    add("VentElbow", Part.makeSphere(r, V(cx, cy, VENT_Z)), flue)
    # cold in / hot out nipples on the top
    for name, dx in (("ColdIn", -150), ("HotOut", 150)):
        add(name, Part.makeCylinder(0.44 * IN, 300, V(cx + dx, cy, H + 20)), copper)
    # gas control valve and burner door at the front bottom
    add("GasValve", Part.makeBox(130, 90, 150, V(cx - 65, DIA - 10, 280)), dark)
    add("BurnerDoor", Part.makeBox(200, 10, 120, V(cx - 100, DIA - 12, 60)), dark)
    # T&P relief valve on the front-right of the jacket, discharge to 6 in off the floor
    tx, ty = cx + R * 0.70, cy + R * 0.70
    add("TPValve", Part.makeBox(50, 50, 70, V(tx - 25, ty - 25, H - 250)), copper)
    add("TPDischarge", Part.makeCylinder(0.44 * IN, H - 250 - 150, V(tx + 40, ty + 40, 150)), copper)
    add("TPArm", Part.makeCylinder(0.44 * IN, 60, V(tx + 25, ty + 25, H - 215), V(1, 1, 0)), copper)
    add("DrainValve", Part.makeCylinder(15, 50, V(cx, DIA - 5, 120), V(0, 1, 0)), dark)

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
        doc = App.newDocument("WaterHeater_Gas50")
    part = build(doc)
    doc.saveAs(OUT)
    shapes = [o.Shape for o in part.Group]
    Part.makeCompound(shapes).exportStep(os.path.join(D, "WaterHeater-Gas50.step"))
    with open(os.path.join(D, "build_report.txt"), "w") as r:
        r.write("bbox %s\nGuiUp %s\n" % (part.Shape.BoundBox, App.GuiUp))
