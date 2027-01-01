# -*- coding: utf-8 -*-
"""Master shower: replace the S-trap with a linear drain, P-trap, vent and arm.

The shower used to drain through an S-trap (link STrap) straight down into the
sewer drop. Code prohibits S-traps and it had no vent. New layout (world mm):

  linear drain along the south wall (Main/build_main_interior.py), end outlet
  at the west end, (7440, 6765)
  -> 2" tailpiece -> 2" P-trap in the joist bay, outlet pointing west (-Y)
  -> short arm -> 2" sanitary tee under the wet wall (Y 6385): the top is the
     vent, rising in the wet wall to the attic; the bottom is the drain
  -> drop to below the joists -> 90 east -> run east under the joists
  -> 3x2 long-turn tee into the 3" building drain at (7440, 7447.5).

The old drop stays for the sump discharge (Wye3); its open top gets a 2" cap.
STrap is hidden. New parts are baked Part::Features (library shapes for the
fittings, plain tubes for pipe), added to the Assembly.

Save headless (freecadcmd, SAVE=1), then graft the GuiDocument:
  python3 Drain/graft_guidoc.py OLD.FCStd Drain/DrainAssembly.FCStd OUT.FCStd
"""
import os, FreeCAD as App, Part
V = App.Vector
R = "/home/joee/github/alieniron/home-cad/"
SAVE = os.environ.get("SAVE", "0") == "1"
rep = open(R + "Drain/master_shower_linear_drain_report.txt", "w")
def w(*a): rep.write(" ".join(str(x) for x in a) + "\n")

d = App.openDocument(R + "Drain/DrainAssembly.FCStd")
lib = App.openDocument(R + "Library/PVC-SCH40/PVC-SCH40.FCStd")   # never saved
asm = d.getObject("Assembly")
# House link "Drain": Pos (6706,7925,1613), YPR (-90,0,90)
M3 = App.Placement(V(6706, 7925, 1613), App.Rotation(-90, 0, 90)).Matrix
M3i = M3.inverse()

def world(o):
    s = Part.getShape(o, "", transform=True).copy(); s.transformShape(M3); return s.BoundBox
b = world(d.getObject("STrap"))
w("STrap world bbox X %.0f-%.0f Y %.0f-%.0f Z %.0f-%.0f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
b = world(d.getObject("Straight003"))
w("old drop world bbox X %.0f-%.0f Y %.0f-%.0f Z %.0f-%.0f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
DROP_X, DROP_Y, DROP_TOP = (b.XMin + b.XMax) / 2, (b.YMin + b.YMax) / 2, b.ZMax
b = world(d.getObject("Straight019"))
BD_Y, BD_Z = (b.YMin + b.YMax) / 2, (b.ZMin + b.ZMax) / 2
w("building drain axis Y %.1f Z %.1f" % (BD_Y, BD_Z))

def mat(xc, yc, zc, o):
    """columns = world images of the local X, Y, Z axes; o = world origin"""
    return App.Matrix(xc[0], yc[0], zc[0], o[0], xc[1], yc[1], zc[1], o[1],
                      xc[2], yc[2], zc[2], o[2], 0, 0, 0, 1)

def libshape(body, cfg, m):
    bd = lib.getObject(body); bd.Part = cfg; lib.recompute()
    s = bd.Shape.copy(); s.transformShape(m); return s

def tube(a, b, ro=30.48, ri=25.4):
    a, b = V(a), V(b); dv = b - a; L = dv.Length; dv.normalize()
    return Part.makeCylinder(ro, L, a, dv).cut(Part.makeCylinder(ri, L, a, dv))

PVC = (0.92, 0.92, 0.94)
def bake(name, shp):
    old = d.getObject(name)
    if old is not None: d.removeObject(name)
    s = shp.copy(); s.transformShape(M3i)
    f = d.addObject("Part::Feature", name); f.Shape = s; f.Label = name
    asm.addObject(f); f.Visibility = True
    bb = shp.BoundBox
    w("%-14s X %.0f-%.0f Y %.0f-%.0f Z %.0f-%.0f" % (name, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
    return f

X = 7440.0                      # drain and branch line (south edge of the shower)
T = V(X, 6765.0, 2540.0)        # trap inlet seat, under the drain's end outlet
# P-trap: library frame has the inlet at the origin rising +Z and the outlet
# seat at (-279.4, 0, 25.4) heading -X. Map local (x,y,z) -> (y, x, -z): inlet
# from above, water seal below, outlet heading -Y.
trap_m = mat((0, 1, 0), (1, 0, 0), (0, 0, -1), T)
OUT = T + V(0, -279.4, -25.4)
# sanitary tee: run along local Z (seats z=0 and 88.9), branch seat (50.8,0,50.8)
TEE_Y = 6385.0                  # middle of the wet-wall plate
tee_o = V(X, TEE_Y, OUT.z - 50.8)
tee_m = mat((0, 1, 0), (-1, 0, 0), (0, 0, 1), tee_o)
TEE_BR = tee_o + V(0, 50.8, 50.8)
TEE_TOP = tee_o + V(0, 0, 88.9)
# 90: seat1 origin (+Z travel), seat2 (76.2,0,76.2) (+X travel); down -> east
elb_o = V(X, TEE_Y, BD_Z + 76.2)
elb_m = mat((0, 1, 0), (1, 0, 0), (0, 0, -1), elb_o)
ELB_OUT = elb_o + V(0, 76.2, -76.2)
# 3x2 long-turn tee: run local Z (downstream seat z=0), branch seat (152.4,0,152.4).
# Building drain flows north (-X) here; branch comes from the west (-Y).
cw_o = V(X - 152.4, BD_Y, BD_Z)
cw_m = mat((0, -1, 0), (0, 0, -1), (1, 0, 0), cw_o)
CW_BR = cw_o + V(152.4, -152.4, 0)

bake("ShowerTailpiece", tube(V(X, T.y, 2600.0), T))
bake("ShowerPTrap", libshape("Body010", "PVCE2", trap_m))
bake("ShowerArm", tube(OUT, TEE_BR))
bake("ShowerVentTee", libshape("Body004", "PVCE2_2_90", tee_m))
bake("ShowerVent", tube(TEE_TOP, V(X, TEE_Y, 5300.0)))
bake("ShowerDrop", tube(tee_o, elb_o))
bake("ShowerElbow", libshape("Body", "PVCE2_90", elb_m))
bake("ShowerRun", tube(ELB_OUT, CW_BR))
bake("ShowerComboTee", libshape("Body004", "PVCE3_2_90LR", cw_m))
cap_m = mat((1, 0, 0), (0, 1, 0), (0, 0, 1), V(DROP_X, DROP_Y, DROP_TOP))
bake("OldDropCap", libshape("Body005", "PVCE2", cap_m))
w("arm length %.1f, drop length %.1f, run length %.1f" % ((OUT - TEE_BR).Length, (tee_o - elb_o).Length, (ELB_OUT - CW_BR).Length))

st = d.getObject("STrap"); st.Visibility = False
try:
    d.getObject("Joint058").Suppressed = True
except Exception as e:
    w("joint058", e)
if SAVE:
    d.save(); w("SAVED")
rep.close()
