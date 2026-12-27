# -*- coding: utf-8 -*-
"""
Build the main-floor wall framing.

Same philosophy as AddOn/build_framing.py: walls are plain data, each built as
loose Part::Feature solids (studs + top/bottom plates), then grouped under a
single App::Part so assemblies can link to one stable target. No Spreadsheet,
no Draft PathArray, no Boolean masking -- the whole floor plan lives in the
WALLS table below and the geometry is reproducible from this script alone.

This replaces the previous GUI/Spreadsheet/PathArray construction. The wall
centerlines were extracted from that model's bottom-plate footprint, so the
plan matches; studs here are placed at true 16" O.C. (the old model used Draft
even-spacing with hand-set counts, so individual stud positions differ).

Run headless:  freecadcmd build_mainframing.py

Units: millimetres. World frame matches the old model (origin at floor center;
footprint X -335.5..335.5 in, Y -156..156 in, Z up). Z=0 is the subfloor top:
bottom plate 0..1.5", studs 1.5..96", top plate 96..97.5".
"""

import os
import FreeCAD as App
import Part

IN = 25.4

# --- Framing parameters -----------------------------------------------------
STUD_W       = 1.5  * IN    # 2x face width, runs along the wall length
EXT_THICK    = 4.0  * IN    # exterior wall depth (2x4 + sheathing nominal here)
INT_THICK    = 3.0  * IN    # interior partition depth
PLATE_T      = 1.5  * IN    # plate thickness in Z (laid flat)
WALL_HEIGHT  = 97.5 * IN    # floor to top of top plate
STUD_SPACING = 16.0 * IN    # on-center

FINISHED = False            # GLOBAL toggle: False = stud wall, True = solid block

# --- Wall layout (centerlines, inches) --------------------------------------
# Each wall is axis-aligned:
#   ("name", orient, center, lo, hi, thick_in)
#   orient "V": vertical wall, centerline at x=center, spans y in [lo, hi]
#   orient "H": horizontal wall, centerline at y=center, spans x in [lo, hi]
# thickness straddles the centerline (center +/- thick/2). Collinear segments
# split by a gap are separate entries -- the gaps are door/passage openings.
WALLS = [
    # Exterior perimeter (4" walls; centerlines inset 2" from the outer face)
    ("Ext_West",  "V", -333.5, -154.0, 154.0, 4.0),
    ("Ext_East",  "V",  333.5, -154.0, 154.0, 4.0),
    ("Ext_South", "H", -154.0, -333.5, 333.5, 4.0),
    # North wall is split by the AddOn opening: the studs are removed across the
    # AddOn's open side (world X 7348..15313 -> local x -46.2..267.4 in), where
    # the AddOn's I-beam carries the load. Two segments flank the opening.
    # The west segment is ALSO broken for a patio-slider rough opening onto the
    # deck (world X 1019..3007 -> local x -295.4..-217.1 in); Slider_Deck fills it.
    ("Ext_North_W",  "H", 154.0, -333.5, -295.4, 4.0),
    ("Ext_North_Wb", "H", 154.0, -217.1,  -46.2, 4.0),
    ("Ext_North_E",  "H", 154.0,  267.4,  333.5, 4.0),

    # Interior partitions (3"), vertical runs
    ("V_n176_a", "V", -176.0, -29.0,  10.0, 3.0),
    ("V_n176_b", "V", -176.0,  13.0,  94.0, 3.0),
    ("V_n176_c", "V", -176.0,  97.0, 152.0, 3.0),
    ("V_n140",   "V", -140.0,  13.0,  94.0, 3.0),
    ("V_n76",    "V",  -76.0,  63.0,  94.0, 3.0),
    ("V_n66",    "V",  -66.0, -152.0,-32.0, 3.0),
    ("V_n39_a",  "V",  -39.0,  13.0,  94.0, 3.0),
    ("V_n39_b",  "V",  -39.0,  97.0, 152.0, 3.0),
    ("V_p30",    "V",   30.0, -152.0, 10.0, 3.0),
    ("V_p267",   "V",  267.0,  80.0, 152.0, 3.0),

    # Interior partitions (3"), horizontal runs
    ("H_n30_a", "H", -30.5, -331.5,-177.5, 3.0),
    ("H_n30_b", "H", -30.5, -174.5, -67.5, 3.0),
    ("H_p11_a", "H",  11.5, -174.5,-141.5, 3.0),
    ("H_p11_b", "H",  11.5, -138.5, -40.5, 3.0),
    ("H_p11_c", "H",  11.5,   31.5, 228.5, 3.0),
    ("H_p95_a", "H",  95.5, -174.5,-141.5, 3.0),
    ("H_p95_b", "H",  95.5, -138.5, -77.5, 3.0),
    ("H_p95_c", "H",  95.5,  -74.5, -40.5, 3.0),
]

# --- Interior door rough openings ------------------------------------------
# wall name -> [(ro_lo, ro_hi)] in the wall's own local axis (inches, same frame
# as WALLS lo/hi). Each gets king + jack studs each side, a cut bottom plate and
# a solid header from the RO head up to the top plate. Door slabs, the closet
# bifold, bath counters and the towel closet live in build_main_interior.py.
#   world X = (x + 335.5) * 25.4,  world Y = (y + 156) * 25.4
RO_HEAD = 82.5   # in above the subfloor (80" door + finished floor + shim)
def _wy(Y): return Y / IN - 156.0     # world Y mm -> local y in
def _wx(X): return X / IN - 335.5     # world X mm -> local x in
DOOR_RO = {
    # master bedroom entry, end of the hall: 30" door, 32" RO (world Y 3314.6-4127.4)
    "V_n176_a": [(_wy(3314.6), _wy(4127.4))],
    # master closet, opens to the master bedroom: 72" bifold, 74" RO centred on the closet
    "V_n176_b": [(_wy(4381.5), _wy(6261.1))],
    # master bath, from the bedroom, near the outside wall: 28" door, 30" RO
    # (28" so its swing clears the end of the vanity, which now runs to this wall)
    "V_n176_c": [(_wy(6985.0), _wy(7747.0))],
    # hall bath, off the hall: 30" door, 32" RO
    "H_p11_b": [(_wx(6604.0), _wx(7416.8))],
    # front door, west exterior wall (named Ext_South in this legacy table: it is
    # the Y=50.8 wall), entry: 36" exterior door, 38" RO, hinged on the north jamb
    "Ext_South": [(_wx(7574.6), _wx(8539.8))],
    # entry -> living room: wide cased opening (~2 doorways, 72" RO, no door),
    # starting at the west wall (3" left for the jack + king against it)
    "V_p30": [(_wy(177.8), _wy(2006.6))],
    # bedroom 2, off the hall, ~a door width from its south wall: 32" door, 34" RO
    "H_n30_b": [(_wx(5079.2), _wx(5943.2))],
}

OUT = os.path.dirname(os.path.abspath(__file__))
DOCNAME = "MainFraming"


def box(l, w, h, x, y, z):
    return Part.makeBox(l, w, h, App.Vector(x, y, z))


def stud_positions(length):
    """Stud left-edge offsets along a wall of the given length, 16" O.C. with a
    flush stud at each end."""
    pos = []
    p = 0.0
    end = length - STUD_W
    while p <= end + 1e-6:
        pos.append(p)
        p += STUD_SPACING
    if not pos or abs(pos[-1] - end) > 1e-6:
        pos.append(end)
    return pos


def build_wall(orient, lo, hi, thick, ros=()):
    """Return a Part.Compound for one wall, in WORLD coordinates, given its
    centerline. Vertical: extends along +y; horizontal: along +x."""
    length = (hi - lo) * IN
    t = thick * IN
    solids = []

    if FINISHED:
        if orient == "V":
            solids.append(box(t, length, WALL_HEIGHT, -t / 2, lo * IN, 0))
        else:
            solids.append(box(length, t, WALL_HEIGHT, lo * IN, -t / 2, 0))
        # caller offsets to the centerline; here lo/center handled below
        return Part.makeCompound(solids), length

    stud_h = WALL_HEIGHT - 2 * PLATE_T
    top0 = WALL_HEIGHT - PLATE_T

    def seg(a0, a1, z0, z1):
        """box along the wall from offset a0..a1 (mm from lo), Z z0..z1"""
        if orient == "V":
            return box(t, a1 - a0, z1 - z0, -t / 2, lo * IN + a0, z0)
        return box(a1 - a0, t, z1 - z0, lo * IN + a0, -t / 2, z0)

    ro = sorted(((a - lo) * IN, (b - lo) * IN) for a, b in ros)
    solids.append(seg(0, length, top0, WALL_HEIGHT))            # top plate
    xs = 0.0                                                    # bottom plate, cut at doors
    for r0, r1 in ro:
        solids.append(seg(xs, r0, 0, PLATE_T)); xs = r1
    solids.append(seg(xs, length, 0, PLATE_T))
    keep = []
    head = RO_HEAD * IN
    for r0, r1 in ro:
        kl, jl, jr, kr = r0 - 2 * STUD_W, r0 - STUD_W, r1, r1 + STUD_W
        keep.append((kl - 1.0, kr + STUD_W + 1.0))
        solids.append(seg(kl, kl + STUD_W, PLATE_T, top0))      # king studs
        solids.append(seg(kr, kr + STUD_W, PLATE_T, top0))
        solids.append(seg(jl, jl + STUD_W, PLATE_T, head))      # jack studs
        solids.append(seg(jr, jr + STUD_W, PLATE_T, head))
        solids.append(seg(jl, jr + STUD_W, head, top0))         # header
    for s in stud_positions(length):
        if any(k0 < s + STUD_W and s < k1 for k0, k1 in keep):
            continue
        solids.append(seg(s, s + STUD_W, PLATE_T, top0))
    return Part.makeCompound(solids), length


# --- build ------------------------------------------------------------------
doc = App.newDocument(DOCNAME)

objs = []
for name, orient, center, lo, hi, thick in WALLS:
    comp, _ = build_wall(orient, lo, hi, thick, DOOR_RO.get(name, ()))
    # translate compound onto its centerline (build_wall put the span on the
    # axis; shift the perpendicular axis to `center`)
    if orient == "V":
        comp.translate(App.Vector(center * IN, 0, 0))
    else:
        comp.translate(App.Vector(0, center * IN, 0))
    o = doc.addObject("Part::Feature", name)
    o.Shape = comp
    o.Label = name
    objs.append(o)

# --- header over the patio-slider rough opening (the Ext_North_W gap) --------
# The slider (Slider_Deck, off the master bedroom) leaves a full-height gap; this
# beam fills from the slider head up to the underside of the top plate so the
# opening reads as a proper framed door head.
HDR_LO, HDR_HI = -295.4, -217.1         # opening span (in), matches the wall split
HDR_CY = 154.0                          # north/deck wall centreline
HDR_T = 4.0                             # exterior wall thickness (in)
HDR_Z0 = 2095.5                         # slider head = door top, mm above the floor
HDR_Z1 = WALL_HEIGHT - PLATE_T          # up to the underside of the top plate
hdr = box((HDR_HI - HDR_LO) * IN, HDR_T * IN, HDR_Z1 - HDR_Z0,
          HDR_LO * IN, (HDR_CY - HDR_T / 2.0) * IN, HDR_Z0)
oh = doc.addObject("Part::Feature", "Header_Slider")
oh.Shape = hdr
oh.Label = "Header_Slider"
objs.append(oh)

# Group under an App::Part whose internal Name is "Part" -- House.FCStd and
# Basement.FCStd link to this file by object name "Part" (label MainFraming).
part = doc.addObject("App::Part", "Part")
part.Label = "MainFraming"
for o in objs:
    part.addObject(o)

doc.recompute()

# Make every wall (and the App::Part) visible. Saving with the GUI layer up
# (offscreen) then writes a GuiDocument.xml so the framing shows by default
# wherever it's linked (Main / House assemblies). Run this build with:
#   flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD build_mainframing.py
BROWN = (0.55, 0.40, 0.24)   # same wood colour as recolor_brown.py
if App.GuiUp:
    for o in objs + [part]:
        if o.ViewObject is not None:
            o.ViewObject.Visibility = True
    for o in objs:
        vo = o.ViewObject
        if vo is None:
            continue
        vo.ShapeColor = BROWN
        try:
            m = vo.ShapeAppearance[0]
            m.DiffuseColor = BROWN + (1.0,)
            vo.ShapeAppearance = [m]
        except Exception:
            pass

# --- save / export ----------------------------------------------------------
fcstd = os.path.join(OUT, DOCNAME + ".FCStd")
step = os.path.join(OUT, DOCNAME + ".step")
stl = os.path.join(OUT, DOCNAME + ".stl")

doc.saveAs(fcstd)
Part.export(objs, step)

import Mesh
compound = Part.makeCompound([o.Shape for o in objs])
Mesh.Mesh(compound.tessellate(1.0)).write(stl)

bb = compound.BoundBox
nstuds = sum(len(stud_positions((hi - lo) * IN)) for _, o2, _, lo, hi, _ in WALLS) if not FINISHED else 0
print("Saved: %s" % fcstd)
print("Mode: %s" % ("FINISHED (blocks)" if FINISHED else "STUD WALL"))
print("Walls: %d   Studs: %d" % (len(objs), nstuds))
print("Overall (in) X x Y x Z = %.1f x %.1f x %.1f"
      % (bb.XLength / IN, bb.YLength / IN, bb.ZLength / IN))
