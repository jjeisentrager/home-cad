# -*- coding: utf-8 -*-
"""Build the generic boiler and water heater library parts, then place them in
the basement utility room against the east face of the chimney (world Y=5080),
both facing east (+Y): the new wall-hung condensing boiler (hung on the chimney face) at the
north end and the water heater south of it (+X). Their vent connectors run
straight back into the chimney. (The house heats with a boiler and radiators;
an earlier version placed a furnace here, and any Furnace link is removed.)

Basement is grounded at the House origin, so basement-local == world coords.
Run OFFSCREEN so GuiDocument.xml survives:
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD /abs/Basement/place_utility.py
"""
import os, runpy
import FreeCAD as App, Part
R = "/home/joee/github/alieniron/home-cad"
V = App.Vector
rep = open(os.path.join(R, "Basement/place_utility_report.txt"), "w", buffering=1)
def P(*a): rep.write(" ".join(str(x) for x in a) + "\n"); rep.flush()

FLOOR = 101.6
CHIM_X0, CHIM_X1, CHIM_FACE = 9855.2, 11658.6, 5080.0
GAP_BACK = 25.0          # air gap between the water heater and the chimney (the boiler hangs on its backer)
BOIL_X0 = CHIM_X0 + 50.0
WH_X0 = BOIL_X0 + 21 * 25.4 + 150.0   # unchanged from the furnace layout

P("start"); runpy.run_path(os.path.join(R, "Library/Boiler-Condensing/build_boiler.py")); P("boiler built")
runpy.run_path(os.path.join(R, "Library/WaterHeater-Gas50/build_water_heater.py"))
bdoc = App.openDocument(os.path.join(R, "Library/Boiler-Condensing/Boiler-Condensing.FCStd"))
wdoc = App.openDocument(os.path.join(R, "Library/WaterHeater-Gas50/WaterHeater-Gas50.FCStd"))

P("parts built"); bas = App.openDocument(os.path.join(R, "Basement/Basement.FCStd")); P("basement open")
asm = bas.getObject("Assembly")
if bas.getObject("Furnace") is not None:
    bas.removeObject("Furnace"); P("removed the old Furnace link")
JOBS = [
    ("Boiler", bdoc.getObject("Part"), V(BOIL_X0 + 40.0, CHIM_FACE, FLOOR)),
    ("WaterHeater", wdoc.getObject("Part"), V(WH_X0, CHIM_FACE + GAP_BACK, FLOOR)),
]
for name, part, base in JOBS:
    if bas.getObject(name) is not None:
        bas.removeObject(name)
    lnk = bas.addObject("App::Link", name)
    lnk.LinkedObject = part
    lnk.Label = name
    lnk.Placement = App.Placement(base, App.Rotation())
    if asm is not None:
        asm.addObject(lnk)
    lnk.Visibility = True
    if App.GuiUp and lnk.ViewObject is not None:
        lnk.ViewObject.Visibility = True
bas.recompute()
bas.save()

for name, part, base in JOBS:
    o = bas.getObject(name)
    s = Part.makeCompound([c.Shape for c in o.LinkedObject.Group]).copy()
    s.transformShape(o.Placement.Matrix)
    bb = s.BoundBox
    P("%-12s X[%.1f,%.1f] Y[%.1f,%.1f] Z[%.1f,%.1f]" % (name, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
P("recompute errors:", bas.recompute())
P("GuiUp", App.GuiUp)
P("DONE"); rep.close()
