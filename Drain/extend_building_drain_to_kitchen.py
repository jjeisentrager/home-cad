# -*- coding: utf-8 -*-
"""Fix 3: extend the 3" building drain south to the AddOn kitchen drain and hook it up.

The AddOn kitchen drain (Drain/DrainAddOn.FCStd, placed in the House through
AddOn -> Assembly002) ends in a 2" horizontal run in the floor framing that stops
just inside the east foundation wall, pointing west, at joist height. The 3"
building drain stopped at its south cleanout (BaseCleanout, X ~8574).

New parts, baked Part::Features in DrainAssembly (world mm, house frame):
  2" pipe continuing the kitchen run west to the building-drain line
  -> 2" 90 turning down -> short 2" drop
  -> 3x2 long-turn tee (combination) on the 3" building drain, branch up
  3" pipe from the old south cleanout to that tee; a 3" nipple and a cleanout
  cap at the new south end. BaseCleanout is hidden (the run continues there).

Save headless (freecadcmd, SAVE=1), then graft the GuiDocument:
  python3 Drain/graft_guidoc.py OLD.FCStd Drain/DrainAssembly.FCStd OUT.FCStd
"""
import os, FreeCAD as App, Part
V = App.Vector
R = "/home/joee/github/alieniron/home-cad/"
SAVE = os.environ.get("SAVE", "0") == "1"
rep = open(R + "Drain/extend_building_drain_to_kitchen_report.txt", "w", buffering=1)
def w(*a): rep.write(" ".join(str(x) for x in a) + "\n")

d = App.openDocument(R + "Drain/DrainAssembly.FCStd")
lib = App.openDocument(R + "Library/PVC-SCH40/PVC-SCH40.FCStd")   # never saved
asm = d.getObject("Assembly")
M3 = App.Placement(V(6706, 7925, 1613), App.Rotation(-90, 0, 90)).Matrix   # House link "Drain"
M3i = M3.inverse()

# ---- where the kitchen run really ends: House AddOn -> Assembly002 -> DrainAddOn
h = App.openDocument(R + "House/House.FCStd")
ao = App.openDocument(R + "AddOn/AddOn_Assembly.FCStd")
MA = h.getObject("AddOn").Placement.Matrix.multiply(ao.getObject("Assembly002").Placement.Matrix)
ka = App.openDocument(R + "Drain/DrainAddOn.FCStd")
run = ka.getObject("Straight004")
s = Part.getShape(run.LinkedObject, "", needSubElement=False, transform=False).copy()
s.transformShape(run.Placement.Matrix); s.transformShape(MA)
circ = [e for e in s.Edges if hasattr(e.Curve, "Radius") and e.Curve.Radius > 28]
end = min(circ, key=lambda e: e.Curve.Center.y).Curve.Center
far = max(circ, key=lambda e: e.Curve.Center.y).Curve.Center
w("kitchen run: west end (%.1f, %.1f, %.1f), east end (%.1f, %.1f, %.1f)" % (end.x, end.y, end.z, far.x, far.y, far.z))
XK, YK, ZK = end.x, end.y, end.z

def world(o):
    s = Part.getShape(o, "", transform=True).copy(); s.transformShape(M3); return s.BoundBox
b = world(d.getObject("Straight019"))
BD_Y, BD_Z = (b.YMin + b.YMax) / 2, (b.ZMin + b.ZMax) / 2
bt = world(d.getObject("BaseSanTee")); bc = world(d.getObject("BaseCleanout"))
w("building drain axis Y %.1f Z %.1f; BaseSanTee X %.1f-%.1f; BaseCleanout X %.1f-%.1f" % (BD_Y, BD_Z, bt.XMin, bt.XMax, bc.XMin, bc.XMax))

def mat(xc, yc, zc, o):
    return App.Matrix(xc[0], yc[0], zc[0], o[0], xc[1], yc[1], zc[1], o[1],
                      xc[2], yc[2], zc[2], o[2], 0, 0, 0, 1)
def libshape(body, cfg, m):
    bd = lib.getObject(body); bd.Part = cfg; lib.recompute()
    s = bd.Shape.copy(); s.transformShape(m); return s
def tube(a, b, ro, ri):
    a, b = V(a), V(b); dv = b - a; L = dv.Length; dv.normalize()
    return Part.makeCylinder(ro, L, a, dv).cut(Part.makeCylinder(ri, L, a, dv))
P2 = dict(ro=30.16, ri=26.6)     # 2" sch 40: OD 2.375", ID 2.067"
P3 = dict(ro=44.45, ri=38.95)    # 3" sch 40: OD 3.5", ID 3.068"
def bake(name, shp):
    old = d.getObject(name)
    if old is not None: d.removeObject(name)
    s = shp.copy(); s.transformShape(M3i)
    f = d.addObject("Part::Feature", name); f.Shape = s; f.Label = name
    asm.addObject(f); f.Visibility = True
    bb = shp.BoundBox
    w("%-16s X %.0f-%.0f Y %.0f-%.0f Z %.0f-%.0f" % (name, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
    return f

w("lib CleanoutCap configs:", lib.getObject("Body005").getEnumerationsOfProperty("Part"))
w("lib Body004 configs:", lib.getObject("Body004").getEnumerationsOfProperty("Part"))

# 3x2 long-turn tee on the building drain, branch straight up, the kitchen drop on the branch.
# Library: run along local Z (downstream seat z=0, upstream 165.1), branch seat (152.4,0,152.4).
# Flow is north (-X): local Z -> world +X (upstream is south), local X -> world +Z (branch up).
cw_o = V(XK - 152.4, BD_Y, BD_Z)
cw_m = mat((0, 0, 1), (0, -1, 0), (1, 0, 0), cw_o)
CW_BR = cw_o + V(152.4, 0, 152.4)          # branch seat (top)
CW_UP = cw_o + V(165.1, 0, 0)              # upstream (south) run seat
# 2" 90: seat1 at the origin (pipe below it, axis Z), seat2 (76.2,0,76.2) along local X.
# local X -> world +Y (the kitchen run comes from the east), local Z -> world +Z.
el_o = V(XK, BD_Y, ZK - 76.2)
el_m = mat((0, 1, 0), (-1, 0, 0), (0, 0, 1), el_o)
EL_H = el_o + V(0, 76.2, 76.2)             # horizontal seat, on the kitchen run's axis

bake("KitchenRunExt", tube(V(XK, YK, ZK), EL_H, **P2))
bake("KitchenElbow", libshape("Body", "PVCE2_90", el_m))
bake("KitchenDrop", tube(el_o, CW_BR, **P2))
bake("KitchenComboTee", libshape("Body004", "PVCE3_2_90LR", cw_m))
x0 = bc.XMin                                # pipe starts where the old cap sat, in the tee's socket
bake("BuildingDrainExt", tube(V(x0, BD_Y, BD_Z), cw_o, **P3))
CO_S = CW_UP + V(101.6, 0, 0)
bake("BuildingDrainEndNipple", tube(CW_UP, CO_S, **P3))
try:
    bake("BuildingDrainEndCO", libshape("Body005", "PVCE3", mat((0, 1, 0), (0, 0, 1), (1, 0, 0), CO_S)))
except Exception as e:
    w("3in cap config failed:", e)
w("kitchen run extension %.1f, drop %.1f, 3in extension %.1f (%.1f ft)" % ((EL_H - V(XK, YK, ZK)).Length, (el_o - CW_BR).Length, (cw_o - V(x0, BD_Y, BD_Z)).Length, (cw_o.x - x0) / 304.8))
w("kitchen combo tee at X %.1f; from the sewer drop (X 6706) %.1f ft" % (cw_o.x, (cw_o.x - 6706) / 304.8))

d.getObject("BaseCleanout").Visibility = False
if SAVE:
    d.save(); w("SAVED")
rep.close()
