# -*- coding: utf-8 -*-
"""
Build the basement partition framing: two rooms on the NORTH end of the
basement with a hallway between them (2x4 stud walls + framed door openings +
door slabs), then link the result into Basement.FCStd's Assembly.

  Room A  (under main-floor Bedroom 2, WEST side)  : 120" wide x 220" long
  Room B  (under the Master bedroom,   EAST side)  : 120" wide x 190" long
  Hallway between them (~53"), under the centre beam; the north-wall
  penetration ("big hole", Y 3500-4500) lands at the end of the hall.

Both rooms start at the north foundation wall's inner face (X=152.4) and run
south (+X). Each room's door is in its hall-side long wall, rough opening
starting 120" from the OUTSIDE of the north wall (X=3048), directly across
the hall from the other.

Foundation walls are 6" (inner faces X=152.4 / Y=152.4 / Y=7772.4, see
place_laundry.py). Walls run slab top (Z=101.6) to the joist underside
(Z=2362). World coords (Basement is grounded at the House origin).

Run OFFSCREEN GUI so GuiDocument.xml survives and colours stick:
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD build_basement_framing.py
"""
import os
import FreeCAD as App
import Part
try:
    import FreeCADGui as Gui  # noqa: F401
except Exception:
    pass

IN = 25.4
R = "/home/joee/github/alieniron/home-cad"
OUT = os.path.join(R, "Basement")
rep = open(os.path.join(OUT, "basement_framing_report.txt"), "w", buffering=1)
def P(*a): rep.write(" ".join(str(x) for x in a) + "\n")

SLAB = 101.6                  # slab top
JOIST_BOT = 2362.0            # underside of floor joists
WALL_H = JOIST_BOT - SLAB     # 2260.4
STUD_W = 1.5 * IN
T = 3.5 * IN                  # 2x4 stud depth
PLATE_T = 1.5 * IN
OC = 16.0 * IN

FDN_IN = 152.4                # inner face of the 6" foundation walls
EAST_IN = 7925.0 - FDN_IN     # 7772.4
ROOM_W = 120.0 * IN           # 3048
A_LEN = 220.0 * IN            # 5588
B_LEN = 190.0 * IN            # 4826

DOOR_W = 32.0 * IN            # slab width
DOOR_H = 80.0 * IN
DOOR_T = 1.375 * IN
RO_W = DOOR_W + 2.0 * IN      # 34" rough opening
RO_H = 82.5 * IN              # rough-opening head above slab
RO_X0 = 120.0 * IN            # opening starts 120" from the outside of the north wall (X=0)

# interior extents
A_X1 = FDN_IN + A_LEN                # 5740.4
A_Y1 = FDN_IN + ROOM_W               # 3200.4  (room A interior east face)
B_X1 = FDN_IN + B_LEN                # 4978.4
B_Y0 = EAST_IN - ROOM_W              # 4724.4  (room B interior west face)

# walls: (name, axis the wall runs along, start, end, perpendicular face min, door RO or None)
# 'x' walls run along world X; 'y' walls along world Y. perp = min coord of the wall thickness.
WALLS = [
    ("RoomA_HallWall", "x", FDN_IN, A_X1 + T, A_Y1, (RO_X0, RO_X0 + RO_W)),
    ("RoomA_SouthWall", "y", FDN_IN, A_Y1, A_X1, None),
    ("RoomB_HallWall", "x", FDN_IN, B_X1 + T, B_Y0 - T, (RO_X0, RO_X0 + RO_W)),
    ("RoomB_SouthWall", "y", B_Y0, EAST_IN, B_X1, None),
]


def bx(ax, a0, a1, p0, z0, z1):
    """Box spanning [a0,a1] along the wall axis, the wall thickness from p0,
    and Z z0..z1 above the slab (world Z)."""
    if ax == "x":
        return Part.makeBox(a1 - a0, T, z1 - z0, App.Vector(a0, p0, SLAB + z0))
    return Part.makeBox(T, a1 - a0, z1 - z0, App.Vector(p0, a0, SLAB + z0))


def wall(ax, a0, a1, p0, door):
    s = []
    top0 = WALL_H - PLATE_T
    s.append(bx(ax, a0, a1, p0, top0, WALL_H))                 # top plate
    if door:                                                   # bottom plate cut at the door
        s.append(bx(ax, a0, door[0], p0, 0, PLATE_T))
        s.append(bx(ax, door[1], a1, p0, 0, PLATE_T))
    else:
        s.append(bx(ax, a0, a1, p0, 0, PLATE_T))
    keep_out = None
    if door:
        r0, r1 = door
        kl, jl, jr, kr = r0 - 2 * STUD_W, r0 - STUD_W, r1, r1 + STUD_W
        keep_out = (kl - 1.0, kr + STUD_W + 1.0)
        s.append(bx(ax, kl, kl + STUD_W, p0, PLATE_T, top0))       # king studs
        s.append(bx(ax, kr, kr + STUD_W, p0, PLATE_T, top0))
        s.append(bx(ax, jl, jl + STUD_W, p0, PLATE_T, RO_H))       # jack studs
        s.append(bx(ax, jr, jr + STUD_W, p0, PLATE_T, RO_H))
        s.append(bx(ax, jl, jr + STUD_W, p0, RO_H, top0))         # header (solid, to top plate)
    p = a0
    end = a1 - STUD_W
    pos = []
    while p <= end + 1e-6:
        pos.append(p); p += OC
    if abs(pos[-1] - end) > 1e-6:
        pos.append(end)
    for q in pos:
        if keep_out and keep_out[0] < q + STUD_W and q < keep_out[1]:
            continue
        s.append(bx(ax, q, q + STUD_W, p0, PLATE_T, top0))
    return Part.makeCompound(s)


doc = App.newDocument("BasementFraming")
walls, doors = [], []
for name, ax, a0, a1, p0, door in WALLS:
    o = doc.addObject("Part::Feature", name)
    o.Shape = wall(ax, a0, a1, p0, door)
    walls.append(o)

# door slabs, swung 90 deg open into each room, hinged on the north (low-X) jamb
hx = RO_X0 + (RO_W - DOOR_W) / 2.0          # hinge-side edge of the slab
for name, yface, sgn in (("Door_RoomA", A_Y1, -1), ("Door_RoomB", B_Y0, +1)):
    y0 = yface if sgn > 0 else yface - DOOR_W
    o = doc.addObject("Part::Feature", name)
    o.Shape = Part.makeBox(DOOR_T, DOOR_W, DOOR_H, App.Vector(hx, y0, SLAB))
    doors.append(o)

part = doc.addObject("App::Part", "Part")
part.Label = "BasementFraming"
for o in walls + doors:
    part.addObject(o)
doc.recompute()

if App.GuiUp:
    for o in walls:
        o.ViewObject.ShapeColor = (0.55, 0.40, 0.24)
    for o in doors:
        o.ViewObject.ShapeColor = (0.93, 0.92, 0.89)
    for o in walls + doors + [part]:
        o.ViewObject.Visibility = True
fc = os.path.join(OUT, "BasementFraming.FCStd")
doc.saveAs(fc)
Part.export(walls + doors, os.path.join(OUT, "BasementFraming.step"))

for o in walls + doors:
    b = o.Shape.BoundBox
    P("%-16s X[%.1f,%.1f] Y[%.1f,%.1f] Z[%.1f,%.1f]" % (o.Name, b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
P("Room A interior X[%.1f,%.1f] Y[%.1f,%.1f] = %.0f x %.0f in" % (FDN_IN, A_X1, FDN_IN, A_Y1, A_LEN / IN, ROOM_W / IN))
P("Room B interior X[%.1f,%.1f] Y[%.1f,%.1f] = %.0f x %.0f in" % (FDN_IN, B_X1, B_Y0, EAST_IN, B_LEN / IN, ROOM_W / IN))
P("Hall Y[%.1f,%.1f] = %.1f in clear" % (A_Y1 + T, B_Y0 - T, (B_Y0 - T - A_Y1 - T) / IN))
P("Door RO X[%.1f,%.1f], head Z %.1f" % (RO_X0, RO_X0 + RO_W, SLAB + RO_H))

# --- link into the Basement assembly (idempotent) ---------------------------
bas = App.openDocument(os.path.join(OUT, "Basement.FCStd"))
asm = bas.getObject("Assembly")
old = bas.getObject("BasementFraming")
if old is not None:
    bas.removeObject("BasementFraming")
lnk = bas.addObject("App::Link", "BasementFraming")
lnk.LinkedObject = part
lnk.Label = "BasementFraming"
lnk.Placement = App.Placement()
asm.addObject(lnk)
lnk.Visibility = True
if App.GuiUp and lnk.ViewObject is not None:
    lnk.ViewObject.Visibility = True
bas.recompute()
bas.save()
P("linked into Basement.FCStd Assembly:", [o.Name for o in asm.Group])
P("DONE")
rep.close()
