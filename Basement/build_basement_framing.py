# -*- coding: utf-8 -*-
"""
Build the basement partition framing: two rooms on the NORTH end of the
basement with a hallway between them (2x4 stud walls + framed door openings +
door slabs), then link the result into Basement.FCStd's Assembly.

  Room A  (under main-floor Bedroom 2, WEST side)  : 120" wide x 220" long
  Room B  (under the Master bedroom,   EAST side)  : 120" wide x 190" long
  Bathroom (south of Room B, EAST side)            : 120" wide x ~57.6" long
           (its south wall stands 1" north of the 4" sewer drop, so the
           drop, the sewer and the sump discharge are in the utility room)
  Utility  (south of the bath, EAST side)          : 120" wide x ~190" long
  Room C   (south of Room A, WEST side, across from the bath): 100" along
           the hall x 120" (west foundation to the hall wall)
  (all dimensions are INSIDE faces of the walls)
  Hallway between them (~53"), under the centre beam; the north-wall
  penetration ("big hole", Y 3500-4500) lands at the end of the hall.

Both rooms start at the north foundation wall's inner face (X=152.4) and run
south (+X). Each room's door is in its hall-side long wall, rough opening
starting 120" from the OUTSIDE of the north wall (X=3048), directly across
the hall from the other. The bath (28" door) and utility (32" door) open to
the hall with 18" between their openings, centred on the partition between
them, each hinged on the 18" side. The utility room's hall wall stops at the
chimney (its masonry closes that stretch).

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
BATH_X0 = B_X1 + T                   # 5067.3
# The bath/utility partition sits just NORTH of the 4" sewer drop (centreline
# X 6706; its 4" sanitary-tee hubs reach X 6644): its south face clears the
# hubs by 1", so the drop, the sewer and the sump discharge are all on the
# utility side. (It used to stand 1" south of the pipe, on the bath side.)
SEWER_X, SEWER_HUB_R = 6706.0, 62.0
BATH_X1 = SEWER_X - SEWER_HUB_R - 1.0 * IN - T   # 6529.7 (bath ~57.6" long)
UT_X0 = BATH_X1 + T                  # 6618.6
UT_X1 = 11709.4                      # south wall unchanged (utility ~190" long)
CHIM_X0, CHIM_X1 = 9855.2, 11658.6   # chimney mass N/S faces (stands on the hall-wall line)
PART_C = BATH_X1 + T / 2.0           # partition centre
GAP18 = 18.0 * IN
BATH_RO = (PART_C - GAP18 / 2 - 30.0 * IN, PART_C - GAP18 / 2)    # 28" door, 30" RO
UT_RO = (PART_C + GAP18 / 2, PART_C + GAP18 / 2 + 34.0 * IN)      # 32" door, 34" RO
C_X0 = A_X1 + T                      # 5829.3  (room C north face = room A south wall)
C_X1 = C_X0 + 100.0 * IN             # 8369.3
C_RO = ((C_X0 + C_X1 - RO_W) / 2, (C_X0 + C_X1 + RO_W) / 2)       # 32" door centred on the room

# walls: (name, axis the wall runs along, start, end, perpendicular face min, [door ROs])
# 'x' walls run along world X; 'y' walls along world Y. perp = min coord of the wall thickness.
WALLS = [
    ("RoomA_HallWall", "x", FDN_IN, A_X1 + T, A_Y1, [(RO_X0, RO_X0 + RO_W)]),
    ("RoomC_HallWall", "x", C_X0, C_X1 + T, A_Y1, [C_RO]),
    ("RoomC_SouthWall", "y", FDN_IN, A_Y1, C_X1, []),
    ("RoomA_SouthWall", "y", FDN_IN, A_Y1, A_X1, []),
    ("RoomB_HallWall", "x", FDN_IN, B_X1 + T, B_Y0 - T, [(RO_X0, RO_X0 + RO_W)]),
    ("RoomB_SouthWall", "y", B_Y0, EAST_IN, B_X1, []),
    ("BathUtil_HallWall", "x", BATH_X0, CHIM_X0, B_Y0 - T, [BATH_RO, UT_RO]),
    ("Util_HallWall_S", "x", CHIM_X1, UT_X1, B_Y0 - T, []),
    ("Bath_UtilPartition", "y", B_Y0, EAST_IN, BATH_X1, []),
    ("Util_SouthWall", "y", B_Y0 - T, EAST_IN, UT_X1, []),
]


def bx(ax, a0, a1, p0, z0, z1):
    """Box spanning [a0,a1] along the wall axis, the wall thickness from p0,
    and Z z0..z1 above the slab (world Z)."""
    if ax == "x":
        return Part.makeBox(a1 - a0, T, z1 - z0, App.Vector(a0, p0, SLAB + z0))
    return Part.makeBox(T, a1 - a0, z1 - z0, App.Vector(p0, a0, SLAB + z0))


# Stud bays kept clear for pipes crossing a wall: wall -> [(a0, a1)] along its axis.
# The 3 in. building drain crosses the utility room's south wall at Y 7402-7491.
# The building drain junction and the main-vent elbows cross the bath/utility
# partition at Y 7213-7509.
PIPE_CLEAR = {"Util_SouthWall": [(7396.0, 7497.0)],
              "Bath_UtilPartition": [(7207.0, 7515.0)]}


def wall(ax, a0, a1, p0, doors, name=""):
    s = []
    top0 = WALL_H - PLATE_T
    s.append(bx(ax, a0, a1, p0, top0, WALL_H))                 # top plate
    xs = a0                                                    # bottom plate, cut at doors
    for r0, r1 in sorted(doors):
        s.append(bx(ax, xs, r0, p0, 0, PLATE_T)); xs = r1
    s.append(bx(ax, xs, a1, p0, 0, PLATE_T))
    keep = []
    for r0, r1 in doors:
        kl, jl, jr, kr = r0 - 2 * STUD_W, r0 - STUD_W, r1, r1 + STUD_W
        keep.append((kl - 1.0, kr + STUD_W + 1.0))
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
        if any(k0 < q + STUD_W and q < k1 for k0, k1 in keep):
            continue
        for c0, c1 in PIPE_CLEAR.get(name, []):
            if c0 < q + STUD_W and q < c1:
                q = c1                       # slide the stud just past the pipe
        s.append(bx(ax, q, q + STUD_W, p0, PLATE_T, top0))
    return Part.makeCompound(s)


doc = App.newDocument("BasementFraming")
walls, doors = [], []
for name, ax, a0, a1, p0, door in WALLS:
    o = doc.addObject("Part::Feature", name)
    o.Shape = wall(ax, a0, a1, p0, door, name)
    walls.append(o)

# door slabs, swung 90 deg open into each room.
# (name, RO, slab width, room-side wall face Y, +1 room is +Y / -1 room is -Y, hinge 'n'|'s')
DOORS = [
    ("Door_RoomA", (RO_X0, RO_X0 + RO_W), DOOR_W, A_Y1, -1, "n"),
    ("Door_RoomB", (RO_X0, RO_X0 + RO_W), DOOR_W, B_Y0, +1, "n"),
    ("Door_RoomC", C_RO, DOOR_W, A_Y1, -1, "n"),
    ("Door_Bath", BATH_RO, 28.0 * IN, B_Y0, +1, "s"),
    ("Door_Utility", UT_RO, DOOR_W, B_Y0, +1, "n"),
]
for name, (r0, r1), w, yface, sgn, hinge in DOORS:
    hx = r0 + IN if hinge == "n" else r1 - IN - DOOR_T
    y0 = yface if sgn > 0 else yface - w
    o = doc.addObject("Part::Feature", name)
    o.Shape = Part.makeBox(DOOR_T, w, DOOR_H, App.Vector(hx, y0, SLAB))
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
P("Room C interior X[%.1f,%.1f] Y[%.1f,%.1f] = %.0f x %.0f in; door RO X[%.1f,%.1f]" % (C_X0, C_X1, FDN_IN, A_Y1, (C_X1 - C_X0) / IN, ROOM_W / IN, C_RO[0], C_RO[1]))
P("Hall Y[%.1f,%.1f] = %.1f in clear" % (A_Y1 + T, B_Y0 - T, (B_Y0 - T - A_Y1 - T) / IN))
P("Bath interior X[%.1f,%.1f] = %.0f in; Utility interior X[%.1f,%.1f] = %.0f in" % (BATH_X0, BATH_X1, (BATH_X1 - BATH_X0) / IN, UT_X0, UT_X1, (UT_X1 - UT_X0) / IN))
P("Door RO A/B X[%.1f,%.1f]; bath RO X[%.1f,%.1f]; utility RO X[%.1f,%.1f]; gap %.1f in; head Z %.1f" % (
    RO_X0, RO_X0 + RO_W, BATH_RO[0], BATH_RO[1], UT_RO[0], UT_RO[1], (UT_RO[0] - BATH_RO[1]) / IN, SLAB + RO_H))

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
