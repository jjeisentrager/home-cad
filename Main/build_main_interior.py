# -*- coding: utf-8 -*-
"""
Main-floor interior fit-out that goes with the door rough openings framed in
build_mainframing.py (DOOR_RO): door slabs, the master-closet bifold, the two
bath counters and the master-bath towel closet.

  Door_Master      30" door, master bedroom entry at the end of the hall,
                   swings into the bedroom, hinged on the north (low-Y) jamb.
  Bifold_Closet    72" 4-panel bifold (shown closed), master closet opens to
                   the master bedroom across its full width.
  Door_MasterBath  28" door near the outside (east) wall, swings into the bath,
                   hinged on the outside-wall jamb so it parks against that wall.
                   (28" so the swing clears the vanity end, which meets this wall.)
  Door_HallBath    30" door off the hall, swings into the bath.
  Door_Front       36" exterior entry door in the west wall (RO X 7574.6-8539.8),
                   opens OUT, hinged on the north jamb, shown open against the
                   outside of the wall. (No stoop/steps modelled outside it.)
  Door_Bedroom2    32" door off the hall, ~a door width from bedroom 2's south
                   wall, swings into the bedroom, hinged on the south jamb.
  MasterCounter    vanity on the wet wall from the bedroom wall to the towel
                   closet; the light switches go on the bedroom wall above its end.
  TowelCloset      12" wide x 24" deep (same as the soffit) floor-to-ceiling
                   linen cabinet between the vanity and the toilet; it stops 15"
                   from the toilet centreline (IPC 405.3.1 side clearance).
  HallCounter      62" vanity on the hall wall, across from the tub.
  Soffit_*         lowered ceiling over each bath counter for the vanity lights:
                   84" AFF bottom, 24" deep, full counter length.
  Shower_*         master shower, 48" x 55" tiled, across the south end of the
                   master bath, linear drain along the south wall; curb, glass
                   panel + 24" glass door, valve and head on the south wall.

Coordinates: world X/Y (mm); Z is Main-assembly local, where the subfloor top
(finished floor reference) is Z = 12.7 (world 2603.5). The App::Part is linked
into Main.FCStd's Assembly with an identity placement, so House picks it up
through its Main AssemblyLink.

Run OFFSCREEN GUI so GuiDocument.xml survives and colours stick:
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD build_main_interior.py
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
OUT = os.path.join(R, "Main")
rep = open(os.path.join(OUT, "main_interior_report.txt"), "w", buffering=1)
def P(*a): rep.write(" ".join(str(x) for x in a) + "\n")

FLOOR = 12.7                     # subfloor top, Main-assembly local Z
CEIL = FLOOR + 97.5 * IN - 12.7  # underside of ceiling drywall (top plate - 1/2")
DOOR_H = 80.0 * IN
DOOR_T = 1.375 * IN
INSET = 1.0 * IN                 # hinge-side slab offset from the RO edge

# wall finished faces (framing faces; see build_mainframing.py WALLS)
X_MB_W = 4013.0                  # V_n176 west face (master bedroom side)
X_MB_E = 4089.4                  # V_n176 east face (closet / master bath side)
Y_HALL_S = 4292.6                # H_p11 south... (bath side) face, hall bath
Y_B2 = 3150.0                    # H_n30 bedroom-2 side face
Y_WET_N = 6426.2                 # H_p95 master-bath side face (wet wall)
X_HB_W = 5003.8                  # V_n140 east face (hall bath west wall)

# rough openings (must match DOOR_RO in build_mainframing.py)
RO_MASTER = (3314.6, 4127.4)     # along Y in V_n176_a
RO_CLOSET = (4381.5, 6261.1)     # along Y in V_n176_b
RO_MBATH = (6985.0, 7747.0)      # along Y in V_n176_c
RO_HBATH = (6604.0, 7416.8)      # along X in H_p11_b
RO_B2 = (5079.2, 5943.2)         # along X in H_n30_b

TOILET_CX = 5627.5 + 241.5       # master toilet outlet / centreline X (place_bath_fixtures.py)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


items = []   # (name, shape, colour)
WHITE = (1.0, 1.0, 1.0)
DOORC = (0.93, 0.92, 0.89)
TOPC = (0.10, 0.10, 0.10)

# --- swinging doors, shown open 90 deg --------------------------------------
w = 30 * IN
y0 = RO_MASTER[0] + INSET
items.append(("Door_Master", box(X_MB_W - w, X_MB_W, y0, y0 + DOOR_T, FLOOR, FLOOR + DOOR_H), DOORC))
y1 = RO_MBATH[1] - INSET
wm = 28 * IN
items.append(("Door_MasterBath", box(X_MB_E, X_MB_E + wm, y1 - DOOR_T, y1, FLOOR, FLOOR + DOOR_H), DOORC))
x1 = RO_HBATH[1] - INSET
items.append(("Door_HallBath", box(x1 - DOOR_T, x1, Y_HALL_S, Y_HALL_S + w, FLOOR, FLOOR + DOOR_H), DOORC))
# front door: 36" x 80" x 1-3/4" exterior slab, opens out (to -Y), hinge at the
# north jamb; RO must match DOOR_RO["Ext_South"] in build_mainframing.py
RO_FRONT = (7574.6, 8539.8)
Y_EXT_W = 0.0                     # outside face of the west exterior wall
wf, tf = 36 * IN, 1.75 * IN
xf = RO_FRONT[0] + INSET
items.append(("Door_Front", box(xf, xf + tf, Y_EXT_W - wf, Y_EXT_W, FLOOR, FLOOR + DOOR_H), (0.20, 0.22, 0.26)))
w2 = 32 * IN
x1 = RO_B2[1] - INSET
items.append(("Door_Bedroom2", box(x1 - DOOR_T, x1, Y_B2 - w2, Y_B2, FLOOR, FLOOR + DOOR_H), DOORC))

# --- master closet bifold (72" = 4 x 18" panels), closed, in the opening ----
BF_T = 1.125 * IN
panels = []
ya = RO_CLOSET[0] + 0.5 * IN
for i in range(4):
    y = ya + i * (18 * IN + 3.0)
    panels.append(box(4051.0 - BF_T / 2, 4051.0 + BF_T / 2, y, y + 18 * IN, FLOOR, FLOOR + DOOR_H))
items.append(("Bifold_Closet", Part.makeCompound(panels), DOORC))

# --- towel closet: floor-to-ceiling linen cabinet ---------------------------
TC_X1 = TOILET_CX - 15 * IN                     # 15" off the toilet centreline
TC_X0 = TC_X1 - 12 * IN                         # 12" wide
TC_Y0, TC_Y1 = Y_WET_N, Y_WET_N + 24 * IN      # 24" deep (= soffit depth)
DOOR_FACE = 0.75 * IN
items.append(("TowelCloset", box(TC_X0, TC_X1, TC_Y0, TC_Y1 - DOOR_FACE, FLOOR, CEIL), WHITE))
split = FLOOR + 36 * IN
items.append(("TowelCloset_Doors", Part.makeCompound([
    box(TC_X0 + 3, TC_X1 - 3, TC_Y1 - DOOR_FACE, TC_Y1, FLOOR + 4 * IN, split - 2),
    box(TC_X0 + 3, TC_X1 - 3, TC_Y1 - DOOR_FACE, TC_Y1, split + 2, CEIL - 3)]), WHITE))

# --- vanities: 34.5" base (21" deep, 4" toe kick ignored) + 1.5" top (22") ---
BASE_H, TOP_T = 34.5 * IN, 1.5 * IN
def vanity(name, x0, x1, ywall, sgn):
    """counter against a wall face at ywall, room on the +Y (sgn=+1) side"""
    yb = ywall + sgn * 21 * IN
    yt = ywall + sgn * 22 * IN
    items.append((name + "_Base", box(x0, x1, min(ywall, yb), max(ywall, yb), FLOOR, FLOOR + BASE_H), WHITE))
    items.append((name + "_Top", box(x0, x1, min(ywall, yt), max(ywall, yt), FLOOR + BASE_H, FLOOR + BASE_H + TOP_T), TOPC))

MC_X0, MC_X1 = X_MB_E, TC_X0
vanity("MasterCounter", MC_X0, MC_X1, Y_WET_N, +1)
vanity("HallCounter", X_HB_W, X_HB_W + 62 * IN, Y_HALL_S, +1)

# --- lowered ceiling (soffit) over each bath counter, for the vanity lights ---
# Drywall-clad soffit hung from the ceiling: bottom 84" above the floor
# (12" drop from the 96" ceiling), 24" out from the wall (2" past the
# counter top), running the length of the counter.
SOFFIT_Z = FLOOR + 84 * IN
SOFFIT_D = 24 * IN
CEILC = (0.97, 0.97, 0.95)
items.append(("Soffit_Master", box(MC_X0, MC_X1, Y_WET_N, Y_WET_N + SOFFIT_D, SOFFIT_Z, CEIL), CEILC))
items.append(("Soffit_Hall", box(X_HB_W, X_HB_W + 62 * IN, Y_HALL_S, Y_HALL_S + SOFFIT_D, SOFFIT_Z, CEIL), CEILC))

# --- master shower: 48" x 55" tiled shower across the south end of the bath --
# Linear drain along the south wall; its outlet and P-trap replace the old
# S-trap stub that sat at world (6705, 6968). The curb starts 16" off the toilet
# centreline (>= 15" side clearance). Entry from the walkway in front of the
# toilet through a 24" glass door at the outside-wall end; fixed glass panel
# behind it. Valve + head on the interior south wall (not the exterior wall).
SH_X0 = 6273.8                  # curb north face (16" off toilet CL)
SH_X1 = 7492.9                  # south wall face (V_n39 north face)
SH_Y0 = Y_WET_N                 # wet wall face
SH_Y1 = 7823.2                  # exterior wall inner face
CURB_W, CURB_H = 4.0 * IN, 4.5 * IN
TILE = 0.5 * IN
DRAIN = (7440.0, 6765.0)        # linear-drain outlet (was the S-trap stub at 6705, 6968)
GRAY = (0.80, 0.80, 0.78)
GLASS = (0.75, 0.88, 0.92)
CHROME = (0.70, 0.72, 0.75)
cx = SH_X0 + CURB_W
items.append(("Shower_Curb", box(SH_X0, cx, SH_Y0, SH_Y1, FLOOR, FLOOR + CURB_H), GRAY))
items.append(("Shower_Floor", box(cx, SH_X1, SH_Y0, SH_Y1, FLOOR, FLOOR + 1.0 * IN), GRAY))
# linear drain along the south wall (48" x 2.5" channel, grate flush with the
# tile), end outlet at (7440, 6765) over the P-trap in Drain/DrainAssembly
# (master_shower_linear_drain.py). The floor slopes one way, toward this wall.
LD_X, LD_W, LD_L = 7440.0, 2.5 * IN, 48 * IN
LD_Y0 = (SH_Y0 + SH_Y1) / 2 - LD_L / 2
items.append(("Shower_LinearDrain", Part.makeCompound([
    box(LD_X - LD_W / 2, LD_X + LD_W / 2, LD_Y0, LD_Y0 + LD_L, FLOOR + 1.0 * IN, FLOOR + 1.0 * IN + 3.0),
    Part.makeCylinder(30.0, 1.0 * IN, App.Vector(DRAIN[0], DRAIN[1], FLOOR))]), CHROME))
TH = FLOOR + 84 * IN
items.append(("Shower_Tile", Part.makeCompound([
    box(cx, SH_X1 - TILE, SH_Y0, SH_Y0 + TILE, FLOOR + 1.0 * IN, TH),        # wet wall
    box(SH_X1 - TILE, SH_X1, SH_Y0, SH_Y1, FLOOR + 1.0 * IN, TH),            # south wall
    box(cx, SH_X1 - TILE, SH_Y1 - TILE, SH_Y1, FLOOR + 1.0 * IN, TH)]), GRAY))  # exterior wall
GL_T = 0.375 * IN
gx = SH_X0 + CURB_W / 2 - GL_T / 2
GZ0, GZ1 = FLOOR + CURB_H, FLOOR + CURB_H + 72 * IN
DOOR_Y0 = SH_Y1 - TILE - 3.0 - 24 * IN
items.append(("Shower_GlassFixed", box(gx, gx + GL_T, SH_Y0 + TILE + 3.0, DOOR_Y0 - 6.0, GZ0, GZ1), GLASS))
items.append(("Shower_GlassDoor", box(gx, gx + GL_T, DOOR_Y0, SH_Y1 - TILE - 3.0, GZ0, GZ1), GLASS))
vy = (SH_Y0 + SH_Y1) / 2
vr = App.Rotation(App.Vector(0, 1, 0), -90)                       # discs facing -X
def disc(r, h, z):
    c = Part.makeCylinder(r, h)
    c.Placement = App.Placement(App.Vector(SH_X1 - TILE, vy, z), vr)
    return c
items.append(("Shower_Valve", disc(90.0, 12.0, FLOOR + 48 * IN), CHROME))
arm = Part.makeCylinder(12.0, 8 * IN)
arm.Placement = App.Placement(App.Vector(SH_X1 - TILE, vy, FLOOR + 80 * IN), vr)
head = Part.makeCylinder(75.0, 20.0)
head.Placement = App.Placement(App.Vector(SH_X1 - TILE - 8 * IN, vy, FLOOR + 80 * IN - 20.0), App.Rotation())
items.append(("Shower_Head", Part.makeCompound([arm, head]), CHROME))

# --- document ----------------------------------------------------------------
doc = App.newDocument("MainInterior")
objs = []
for name, shp, col in items:
    o = doc.addObject("Part::Feature", name)
    o.Shape = shp
    objs.append((o, col))
part = doc.addObject("App::Part", "Part")
part.Label = "MainInterior"
for o, _ in objs:
    part.addObject(o)
doc.recompute()
if App.GuiUp:
    for o, col in objs:
        vo = o.ViewObject
        vo.ShapeColor = col
        try:
            m = vo.ShapeAppearance[0]
            m.DiffuseColor = col + (1.0,)
            vo.ShapeAppearance = [m]
        except Exception:
            pass
        if col == GLASS:
            vo.Transparency = 70
        o.Visibility = True
        vo.Visibility = True
    part.ViewObject.Visibility = True
doc.saveAs(os.path.join(OUT, "MainInterior.FCStd"))
Part.export([o for o, _ in objs], os.path.join(OUT, "MainInterior.step"))

for o, _ in objs:
    b = o.Shape.BoundBox
    P("%-22s X[%.1f,%.1f] Y[%.1f,%.1f] Z[%.1f,%.1f]" % (o.Name, b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
P("Master counter length %.1f in (wall %.1f -> towel closet %.1f; closet ends 15in off toilet CL %.1f)" % ((MC_X1 - MC_X0) / IN, MC_X0, MC_X1, TOILET_CX))
P("Towel closet %.0f x %.0f in, Z %.1f-%.1f" % ((TC_X1 - TC_X0) / IN, (TC_Y1 - TC_Y0) / IN, FLOOR, CEIL))

# --- link into the Main assembly (idempotent) --------------------------------
main = App.openDocument(os.path.join(OUT, "Main.FCStd"))
asm = main.getObject("Assembly")
if main.getObject("Interior") is not None:
    main.removeObject("Interior")
lnk = main.addObject("App::Link", "Interior")
lnk.LinkedObject = part
lnk.Label = "Interior"
lnk.Placement = App.Placement()
asm.addObject(lnk)
lnk.Visibility = True
if App.GuiUp and lnk.ViewObject is not None:
    lnk.ViewObject.Visibility = True
main.recompute()
main.save()
P("Main Assembly group:", [o.Name for o in asm.Group])
P("DONE")
rep.close()
