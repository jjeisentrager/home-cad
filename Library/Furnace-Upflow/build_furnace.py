# -*- coding: utf-8 -*-
"""Generic upflow gas furnace (no specific model): 21 in wide cabinet, 29 in deep,
40 in tall, a supply plenum on top, and a 4 in flue connector that rises beside
the plenum and runs straight back (-Y) into the masonry behind the unit.

Library convention: origin at the back-left-bottom corner, +X width, +Y depth with
the FRONT (service doors) at +Y, +Z up, bottom on Z=0. The flue runs FLUE_BACK mm
behind the back face (into the chimney when the back is set against it).

Builds loose Part::Feature solids inside an App::Part named 'Part' so the
basement assembly can link it. Run with the offscreen GUI so colors and
GuiDocument.xml are saved (see CLAUDE.md):
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD build_furnace.py
"""
import os
import FreeCAD as App, Part

IN = 25.4
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, "Furnace-Upflow.FCStd")
V = App.Vector

W, DEP, H = 21 * IN, 29 * IN, 40 * IN
PLEN_H = 900.0           # supply plenum height above the cabinet
FLUE_D = 4 * IN
FLUE_Z = 2050.0          # flue centerline height (local), under the joists
FLUE_BACK = 140.0        # how far the connector reaches behind the back face


def build(doc):
    for n in [o.Name for o in doc.Objects]:
        if doc.getObject(n) is not None:
            doc.removeObject(n)
    part = doc.addObject("App::Part", "Part")
    part.Label = "Furnace_Upflow"
    solids = []

    def add(name, shape, color):
        f = doc.addObject("Part::Feature", name)
        f.Shape = shape
        part.addObject(f)
        solids.append((f, color))

    steel = (0.80, 0.81, 0.82)
    dark = (0.20, 0.20, 0.22)
    duct = (0.72, 0.74, 0.76)
    flue = (0.55, 0.56, 0.58)

    add("Cabinet", Part.makeBox(W, DEP, H), steel)
    # front doors: two shallow panels proud of the front face
    add("DoorLower", Part.makeBox(W - 40, 6, 0.45 * H - 30, V(20, DEP, 20)), steel)
    add("DoorUpper", Part.makeBox(W - 40, 6, 0.55 * H - 40, V(20, DEP, 0.45 * H + 10)), steel)
    add("SightGlass", Part.makeBox(60, 4, 30, V(W / 2 - 30, DEP + 6, 0.45 * H - 120)), dark)
    add("Handle_Lower", Part.makeBox(120, 15, 20, V(W / 2 - 60, DEP + 6, 0.45 * H - 60)), dark)
    # supply plenum over the back of the cabinet, leaving room at the front for the flue
    pw, pd = W - 30, DEP - 230
    add("SupplyPlenum", Part.makeBox(pw, pd, PLEN_H, V(15, 15, H)), duct)
    # return air: side box on the left (-X) is omitted; show a filter rack slot on the left side
    add("FilterRack", Part.makeBox(25, DEP - 100, 90, V(-25, 50, 40)), dark)
    # flue: up from the top front-right, then straight back into the chimney
    fx, fy = W - 110, DEP - 110
    r = FLUE_D / 2
    add("FlueRiser", Part.makeCylinder(r, FLUE_Z - H + r, V(fx, fy, H)), flue)
    run = fy + FLUE_BACK
    add("FlueRun", Part.makeCylinder(r, run, V(fx, fy, FLUE_Z), V(0, -1, 0)), flue)
    add("FlueElbow", Part.makeSphere(r, V(fx, fy, FLUE_Z)), flue)
    # gas inlet stub on the right side
    add("GasInlet", Part.makeCylinder(0.42 * IN, 60, V(W, DEP - 200, 0.45 * H), V(1, 0, 0)), dark)
    # thermostat/condensate-free; electrical J-box on the right side
    add("JBox", Part.makeBox(30, 100, 100, V(W, 150, 0.70 * H)), dark)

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
        doc = App.newDocument("Furnace_Upflow")
    part = build(doc)
    doc.saveAs(OUT)
    shapes = [o.Shape for o in part.Group]
    Part.makeCompound(shapes).exportStep(os.path.join(D, "Furnace-Upflow.step"))
    with open(os.path.join(D, "build_report.txt"), "w") as r:
        r.write("bbox %s\nGuiUp %s\n" % (part.Shape.BoundBox, App.GuiUp))
