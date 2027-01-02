# -*- coding: utf-8 -*-
"""Generic two-tank water softener (no specific model; size it from a hardness
test): a 10 x 54 in resin tank (about 48,000 grain) with its control valve and a
1 in bypass valve on top, and a 15 x 17 x 36 in brine tank beside it, joined by
the brine line. The 1 in in/out nipples rise from the bypass valve; the drain
line leaves the back of the valve.

Library convention: origin at the back-left-bottom corner, +X width, +Y depth
with the FRONT (valve display, brine lid) at +Y, +Z up, bottom on Z=0. The brine
tank is on the left (X 0..BW), the resin tank on the right.

Builds loose Part::Feature solids inside an App::Part named 'Part'. Run with the
offscreen GUI so colors and GuiDocument.xml are saved (see CLAUDE.md):
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD build_softener.py
"""
import os
import FreeCAD as App, Part

IN = 25.4
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, "Softener-Generic.FCStd")
V = App.Vector

BW, BD, BH = 15 * IN, 17 * IN, 36 * IN      # brine tank
TD, TH = 10 * IN, 54 * IN                   # resin tank
GAP = 60.0
RCX = BW + GAP + TD / 2                     # resin tank centre, local
RCY = BD / 2


def build(doc):
    for n in [o.Name for o in doc.Objects]:
        if doc.getObject(n) is not None:
            doc.removeObject(n)
    part = doc.addObject("App::Part", "Part")
    part.Label = "Softener_Generic"
    solids = []

    def add(name, shape, color):
        f = doc.addObject("Part::Feature", name)
        f.Shape = shape
        part.addObject(f)
        solids.append((f, color))

    resin = (0.16, 0.27, 0.50)
    black = (0.12, 0.12, 0.14)
    brine = (0.20, 0.22, 0.26)
    grey = (0.60, 0.62, 0.64)
    pex = (0.85, 0.85, 0.82)

    r = TD / 2
    add("ResinTank", Part.makeCylinder(r, TH - r, V(RCX, RCY, 0)).fuse(
        Part.makeSphere(r, V(RCX, RCY, TH - r))).removeSplitter(), resin)
    # control valve head: a round-fronted housing on the tank neck
    add("ValveNeck", Part.makeCylinder(45, 40, V(RCX, RCY, TH - 5)), black)
    head = Part.makeBox(190, 170, 210, V(RCX - 95, RCY - 95, TH + 30))
    head = head.fuse(Part.makeCylinder(95, 210, V(RCX, RCY + 75, TH + 30))).removeSplitter()
    add("ValveHead", head, black)
    add("Display", Part.makeBox(90, 6, 60, V(RCX - 45, RCY + 168, TH + 150)), grey)
    # bypass valve on the back of the head, 1 in in/out nipples rising from it
    bz = TH + 120
    add("Bypass", Part.makeBox(150, 70, 70, V(RCX - 75, RCY - 165, bz - 35)), black)
    for name, dx in (("InletNipple", -45), ("OutletNipple", 45)):
        add(name, Part.makeCylinder(0.66 * IN, 250, V(RCX + dx, RCY - 130, bz + 35)), grey)
    # drain line fitting on the side of the head
    add("DrainFitting", Part.makeCylinder(12, 60, V(RCX + 95, RCY, TH + 80), V(1, 0, 0)), grey)
    # brine tank with a lid, and the brine line to the valve
    add("BrineTank", Part.makeBox(BW, BD, BH, V(0, 0, 0)), brine)
    add("BrineLid", Part.makeBox(BW + 10, BD + 10, 25, V(-5, -5, BH)), brine)
    add("BrineWell", Part.makeCylinder(45, 60, V(BW - 70, 70, BH + 25)), grey)
    bl = Part.makePolygon([V(BW - 70, 70, BH + 85), V(BW - 70, 70, TH - 60),
                           V(RCX - 95, 70, TH - 60), V(RCX - 95, 70, TH + 60)])
    add("BrineLine", Part.Wire(bl).makePipeShell([Part.Wire(Part.makeCircle(5, V(BW - 70, 70, BH + 85)))], True, False), pex)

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
        doc = App.newDocument("Softener_Generic")
    part = build(doc)
    doc.saveAs(OUT)
    shapes = [o.Shape for o in part.Group]
    Part.makeCompound(shapes).exportStep(os.path.join(D, "Softener-Generic.step"))
    with open(os.path.join(D, "build_report.txt"), "w") as rr:
        rr.write("bbox %s\nGuiUp %s\n" % (part.Shape.BoundBox, App.GuiUp))
