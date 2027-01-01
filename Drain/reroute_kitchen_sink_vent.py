# -*- coding: utf-8 -*-
"""Re-route the AddOn kitchen sink so its vent rises in the wall (no AAV,
no flat dry vent below the flood rim).

Old: P-trap -> sanitary tee under the sink -> vent runs flat under the counter
(below the flood rim, MRC P3104.5) to the wall bay north of the window.
That bay is behind the dishwasher, and the 2x4 wall can't take a 2 in. arm
bored through the window's doubled jack/king studs.

New (all 2 in., modeled level like the rest of the drain):
  P-trap turned 180 deg to face south -> trap arm south through the sink and
  next cabinet (Y 13726, Z 3080) -> 90 toward the wall -> sanitary tee in the
  first full stud bay south of the window (X 14684, between studs at 14500 and
  14868) -> vent rises straight up in the wall (top kept at Z 5130) and the
  drain drops through the plate -> 90 in the floor -> north along the rim
  side of the joists (boring 4 joists) -> 90 -> joins the existing 2 in. run
  (Straight004) at its east end.
Trap arm about 3.5 ft (limit 8 ft for 2 in.).

Removed from the assembly: SanitaryTee2, Straight003, Elbow004 (old drop),
SanitaryTeeSplit, CleanoutCap, Straight, Elbow005, Straight005, Elbow006,
Straight006 (old vent), and the suppressed joints that referenced them.
New parts are baked Part::Features in DrainAddOn-local coordinates
(world = House AddOn.Placement x local; Assembly002 placements are identity).

Run headless (freecadcmd, env SAVE=1), then graft the old GuiDocument.xml:
  python3 Drain/graft_guidoc.py OLD.FCStd Drain/DrainAddOn.FCStd OUT.FCStd
then recompute + GUI-save AddOn_Assembly and House (Drain/resave_house_gui.py).
"""
import FreeCAD as App, Part, os
V = App.Vector
R = "/home/joee/github/alieniron/home-cad/"
rep = open(R + "Drain/reroute_kitchen_sink_vent_report.txt", "w")
def w(*a): rep.write(" ".join(str(x) for x in a) + "\n")

h = App.openDocument(R + "House/House.FCStd")
d = App.openDocument(R + "Drain/DrainAddOn.FCStd")
PA = h.getObject("AddOn").Placement.Matrix
PAi = PA.inverse()
asm = d.getObject("Assembly")
LIB = {b: Part.getShape(d.getObject(b), "", needSubElement=False, transform=False).copy() for b in ("Body015", "Body004")}

def mat(cx, cy, cz, o):
    m = App.Matrix(cx[0], cy[0], cz[0], o.x, cx[1], cy[1], cz[1], o.y, cx[2], cy[2], cz[2], o.z, 0, 0, 0, 1)
    return m

def bake(name, shape_world, label=None):
    s = shape_world.copy(); s.transformShape(PAi)
    f = d.getObject(name) or d.addObject("Part::Feature", name)
    f.Shape = s; f.Label = label or name
    if f not in asm.Group: asm.addObject(f)
    b = shape_world.BoundBox
    w("%-18s X[%.0f,%.0f] Y[%.0f,%.0f] Z[%.0f,%.0f]" % (name, b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
    return f

def lib(body, m):
    s = LIB[body].copy(); s.transformShape(m); return s

RO, RI = 30.48, 25.40          # this file's 2 in. straights
def tube(p0, p1):
    v = p1 - p0; L = v.Length
    o = Part.makeCylinder(RO, L, p0, v); i = Part.makeCylinder(RI, L, p0, v)
    return o.cut(i)

# --- reference geometry -------------------------------------------------
trap = d.getObject("PTrap001")
TRAP_AX = V(13571.0, 13728.0, 0)        # trap inlet (vertical) axis, world
ZA = 3079.7                              # trap outlet / arm centre height
XT, YT = 14684.0, 14005.0                # wall tee / riser / drop axis
YA = 13726.0                             # arm line (trap outlet after turning)
ZF = 2495.5                              # floor run centre (Straight004)
XR = 13169.5                             # existing run axis X
Y_RUN_END = 13655.0                      # Straight004 east end
Z_VTOP = 5130.0                          # vent top (old Straight006 top)

# --- 1. turn the trap 180 deg about its inlet axis ----------------------
Rw = App.Matrix(); Rw.move(V(-TRAP_AX.x, -TRAP_AX.y, 0)); Rw.rotateZ(3.141592653589793); Rw.move(V(TRAP_AX.x, TRAP_AX.y, 0))
old = trap.Placement
newm = PAi.multiply(Rw).multiply(PA).multiply(old.toMatrix())
if not os.environ.get("DONE_TRAP"):
    trap.Placement = App.Placement(newm)
# outlet socket bottom was at (13291.1, 13730.0) facing -X; turned 180 deg about the inlet axis
seat = V(2 * TRAP_AX.x - 13291.1, 2 * TRAP_AX.y - 13730.0, ZA)
w("trap outlet socket bottom (world):", seat)
X_SEAT = seat.x   # pipe end goes here

# --- 2. remove the old drop and vent ------------------------------------
GONE = ["SanitaryTee2", "Straight003", "Elbow004", "SanitaryTeeSplit", "CleanoutCap",
        "Straight", "Elbow005", "Straight005", "Elbow006", "Straight006"]
gone_objs = [d.getObject(n) for n in GONE if d.getObject(n)]
def refnames(j):
    out = []
    for p in ("Reference1", "Reference2", "ObjectToGround"):
        v = getattr(j, p, None)
        if v is None: continue
        if isinstance(v, tuple) and len(v) == 2:
            out.append(v[0].Name if v[0] else "")
            out += list(v[1])
        elif hasattr(v, "Name"):
            out.append(v.Name)
    return out
for j in list(d.Objects):
    if getattr(j, "JointType", None) is None and "Ground" not in j.Name: continue
    names = refnames(j)
    hit = [n for n in GONE if any(x == n or x.startswith(n + ".") for x in names)]
    w("joint", j.Name, names, "-> delete" if hit else "")
    if hit: d.removeObject(j.Name)
for o in gone_objs:
    if o in asm.Group: asm.removeObject(o)
    w("delete", o.Name); d.removeObject(o.Name)

# --- 3. new parts --------------------------------------------------------
# elbow PVCE2_90 (Body015): leg1 seat at origin, outward -Z; leg2 seat (76.2,0,76.2), outward +X; corner (0,0,76.2)
def elbow(corner, out1, out2):
    lz = V(-out1.x, -out1.y, -out1.z); lx = out2; ly = lz.cross(lx)
    o = corner - lz * 76.2
    return lib("Body015", mat(lx, ly, lz, o))

E = 76.2
# trap arm south
p_e3 = V(XT, YA, ZA)
bake("KitchenTrapArm", tube(V(X_SEAT, YA, ZA), V(XT - E, YA, ZA)), "Kitchen trap arm")
bake("KitchenArmElbow", elbow(p_e3, V(-1, 0, 0), V(0, 1, 0)), "Kitchen trap arm 90")
# sanitary tee PVCE2_2_90 (Body004): run local Z (bottom seat z0, top seat z88.9), branch seat (76.2,0,50.8) axis X
tee_o = V(XT, YT, ZA - 50.8)
tee_m = mat(V(0, -1, 0), V(1, 0, 0), V(0, 0, 1), tee_o)
bake("KitchenWallTee", lib("Body004", tee_m), "Kitchen vent tee (in wall)")
bake("KitchenArmToWall", tube(V(XT, YA + E, ZA), V(XT, YT - 76.2, ZA)), "Kitchen trap arm into wall")
bake("KitchenVentRiser", tube(tee_o + V(0, 0, 88.9), V(XT, YT, Z_VTOP)), "Kitchen vent riser (in wall)")
p_e4 = V(XT, YT, ZF)
bake("KitchenWallDrop", tube(tee_o, p_e4 + V(0, 0, E)), "Kitchen drain drop (in wall)")
bake("KitchenFloorElbow", elbow(p_e4, V(0, 0, 1), V(-1, 0, 0)), "Kitchen floor 90")
p_e5 = V(XR, YT, ZF)
bake("KitchenFloorRun", tube(V(XT - E, YT, ZF), V(XR + E, YT, ZF)), "Kitchen floor run (through joists)")
bake("KitchenRunElbow", elbow(p_e5, V(1, 0, 0), V(0, -1, 0)), "Kitchen run 90")
bake("KitchenRunJoin", tube(V(XR, YT - E, ZF), V(XR, Y_RUN_END, ZF)), "Kitchen run join")

arm = (XT - E - X_SEAT) + 2 * E + (YT - 76.2 - (YA + E)) + 76.2
w("trap arm developed length %.0f mm = %.1f ft" % (arm, arm / 304.8))
d.recompute()
if os.environ.get("SAVE") == "1":
    d.save(); w("SAVED DrainAddOn")
rep.close()
