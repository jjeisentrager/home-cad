# -*- coding: utf-8 -*-
"""Remove the leftover sanitary tee at the old south end of the 3" building drain.

BaseSanTee (and the hidden BaseCleanout cap) marked where the building drain
used to end. Since the drain was extended to the AddOn kitchen
(extend_building_drain_to_kitchen.py) its branch points up with nothing on it.
Delete both and make BuildingDrainExt one straight 3" pipe from the end of
Straight019 to the kitchen combo tee.

Save headless (SAVE=1), then graft the GuiDocument:
  python3 Drain/graft_guidoc.py OLD.FCStd Drain/DrainAssembly.FCStd OUT.FCStd
"""
import os, FreeCAD as App, Part
V = App.Vector
R = "/home/joee/github/alieniron/home-cad/"
SAVE = os.environ.get("SAVE", "0") == "1"
rep = open(R + "Drain/remove_base_san_tee_report.txt", "w", buffering=1)
def w(*a): rep.write(" ".join(str(x) for x in a) + "\n")

d = App.openDocument(R + "Drain/DrainAssembly.FCStd")
M3 = App.Placement(V(6706, 7925, 1613), App.Rotation(-90, 0, 90)).Matrix   # House link "Drain"
M3i = M3.inverse()
def world(o):
    s = Part.getShape(o, "", transform=True).copy(); s.transformShape(M3); return s.BoundBox

b = world(d.getObject("Straight019"))
Y, Z = (b.YMin + b.YMax) / 2, (b.ZMin + b.ZMax) / 2
X0 = b.XMax                                   # south end of the old 3" pipe
X1 = world(d.getObject("BuildingDrainExt")).XMax   # seat in the kitchen combo tee
w("axis Y %.1f Z %.1f; new pipe X %.1f -> %.1f (%.0f mm)" % (Y, Z, X0, X1, X1 - X0))

# joints that reference the removed parts
gone = ("BaseSanTee", "BaseCleanout")
for j in list(d.getObject("Joints").Group if d.getObject("Joints") else []):
    refs = []
    for p in ("Reference1", "Reference2"):
        v = getattr(j, p, None)
        if v and v[0] is not None: refs.append(v[0].Name)
    if any(r in gone for r in refs):
        w("joint removed:", j.Name, refs); d.removeObject(j.Name)
for n in gone:
    if d.getObject(n) is not None:
        d.removeObject(n); w("removed", n)

ro, ri = 44.45, 38.95
a, e = V(X0, Y, Z), V(1, 0, 0)
s = Part.makeCylinder(ro, X1 - X0, a, e).cut(Part.makeCylinder(ri, X1 - X0, a, e))
s.transformShape(M3i)
d.getObject("BuildingDrainExt").Shape = s
d.recompute()
bb = world(d.getObject("BuildingDrainExt"))
w("BuildingDrainExt X %.0f-%.0f Y %.0f-%.0f Z %.0f-%.0f" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
left = [o.Name for o in d.Objects if o.TypeId in ("Part::Feature", "App::Link") and 8000 < world(o).XMin < 8700] if True else []
w("parts starting X 8000-8700 now:", left)
if SAVE:
    d.save(); w("SAVED")
rep.close()
