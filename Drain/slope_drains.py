# -*- coding: utf-8 -*-
"""Fix 6: give every drain its code slope (MRC P3005.3 / MPC Table 704.1).

3 in. and larger at 1/8 in./ft, 2 in. and smaller at 1/4 in./ft.

Method
  * Fittings are placed level; every pipe between two fittings is rebuilt from
    seat to seat, so each pipe carries at least the required slope.
  * The building drain stays fixed where its two 3 in. arms meet the 4 in. double
    wye at the drop (Elbow002 / Elbow003). Each arm rises 1/8 in./ft away from it.
  * A sanitary tee turned on its back (branch up into a horizontal drain) is a
    vertical-to-horizontal change, which MRC Table P3005.1 does not allow. Those
    connections are replaced:
      - hall lavatory + tub: flat 3x2 long-turn TY, side entry, after a 2 in. drop
      - north and hall water closets: flat 3x3 long-turn TY, side entry, after a
        3 in. drop (the TY is modelled here: the library has no 3x3 long-turn TY)
      - master lavatory: 3x2 long-turn TY, top entry (a side entry would cross a
        stud of the basement wall under it)
      - AddOn kitchen: 3 in. run in the AddOn floor, a 60 deg bend, and a 3x3 wye
        rolled up 45 deg at the end of the building drain, with its cleanout.
  * The kitchen's long run in the AddOn floor becomes 3 in. (1/8 in./ft); 2 in. at
    1/4 in./ft over 26 ft would need 6 1/2 in. of fall, which is not there.

World frame = House. DrainAssembly: world = M3 x local. DrainAddOn: world =
House AddOn.Placement x local. New/changed parts are baked Part::Features.

Run headless (env SAVE=1), then graft each GuiDocument:
  python3 Drain/graft_guidoc.py OLD NEW OUT   (DrainAssembly and DrainAddOn)
then Drain/resave_house_gui.py (offscreen GUI, SAVE=1).
"""
import os, math, FreeCAD as App, Part
V = App.Vector
R = "/home/joee/github/alieniron/home-cad/"
SAVE = os.environ.get("SAVE", "0") == "1"
rep = open(R + "Drain/slope_drains_report.txt", "w", buffering=1)
def w(*a): rep.write(" ".join(str(x) for x in a) + "\n")

S2 = 0.25 / 12.0          # 1/4 in./ft
S3 = 0.125 / 12.0         # 1/8 in./ft
P2 = dict(ro=30.16, ri=26.25)
P3 = dict(ro=44.45, ri=38.95)
P4 = dict(ro=57.15, ri=51.05)

h = App.openDocument(R + "House/House.FCStd")
da = App.openDocument(R + "Drain/DrainAssembly.FCStd")
dk = App.openDocument(R + "Drain/DrainAddOn.FCStd")
lib = App.openDocument(R + "Library/PVC-SCH40/PVC-SCH40.FCStd")     # never saved
M3 = App.Placement(V(6706, 7925, 1613), App.Rotation(-90, 0, 90)).Matrix
MK = h.getObject("AddOn").Placement.Matrix
DOCS = {"A": (da, M3, M3.inverse()), "K": (dk, MK, MK.inverse())}

# ---------------------------------------------------------------- helpers
def frame(o, ex, ez):
    ex = V(ex); ez = V(ez); ex.normalize(); ez.normalize()
    ey = ez.cross(ex)
    return App.Matrix(ex.x, ey.x, ez.x, o.x, ex.y, ey.y, ez.y, o.y, ex.z, ey.z, ez.z, o.z, 0, 0, 0, 1)

LIBC = {}
def libshape(body, cfg):
    k = (body, cfg)
    if k not in LIBC:
        b = lib.getObject(body); b.Part = cfg; lib.recompute(); LIBC[k] = b.Shape.copy()
    return LIBC[k].copy()
def place(shape, m):
    s = shape.copy(); s.transformShape(m); return s

def tube(a, b, ro, ri):
    a, b = V(a), V(b); dv = b - a; L = dv.Length; dv.normalize()
    return Part.makeCylinder(ro, L, a, dv).cut(Part.makeCylinder(ri, L, a, dv))

def world_shape(key, name):
    doc, M, _ = DOCS[key]
    s = Part.getShape(doc.getObject(name), "", needSubElement=False, transform=True).copy()
    s.transformShape(M); return s

PIPES = []          # (name, a, b, size) for the slope table
NEW = {"A": {}, "K": {}}
def add(key, name, shp):
    NEW[key][name] = shp
def pipe(key, name, a, b, size):
    add(key, name, tube(a, b, **{2: P2, 3: P3, 4: P4}[size])); PIPES.append((name, V(a), V(b), size))

# elbow: seat1 S1, flow into it along f1, out along f2. Returns (shape, seat2, corner)
ELB = {("2", 90): 76.2, ("2", 45): 31.6, ("3", 90): 101.6, ("3", 45): 42.0, ("3", 60): 58.66}
def elbow(size, ang, S1, f1, f2):
    f1 = V(f1); f2 = V(f2); f1.normalize(); f2.normalize()
    th = math.radians(ang); e = ELB[(str(size), ang)]
    ex = (f2 - f1 * math.cos(th)) * (1.0 / math.sin(th))
    m = frame(V(S1), ex, f1)
    c = V(S1) + f1 * e
    return place(libshape("Body", "PVCE%d_%d" % (size, ang)), m), c + f2 * e, c

# run fittings: origin = downstream seat, ez = upstream along the run, ex = branch side
def combo32(O, up, lat):
    m = frame(V(O), lat, up)
    s = place(libshape("Body004", "PVCE3_2_90LR"), m)
    return s, V(O) + V(up) * 165.1, V(O) + V(up) * 152.4 + V(lat) * 152.4

def _wye33_ports():
    s = libshape("Body004", "PVCE3_3_45"); best = None
    for e in s.Edges:
        c = e.Curve
        if hasattr(c, "Radius") and e.isClosed() and abs(c.Radius - 44.45) < 0.2 and abs(c.Axis.x) > 0.5:
            if best is None or c.Center.x < best.x: best = V(c.Center)
    return best
WYE_B = None
def wye33(O, up, ex):
    m = frame(V(O), ex, up)
    s = place(libshape("Body004", "PVCE3_3_45"), m)
    b = V(O) + V(ex) * WYE_B.x + V(up) * WYE_B.z
    bout = V(ex) * 0.70711 + V(up) * 0.70711
    return s, V(O) + V(up) * 241.3, b, bout

LT_RUN, LT_ZC, LT_LAT = 190.5, 127.0, 101.6
def ltty33_local():
    """3x3 long-turn TY: run along z (downstream seat z=0, upstream z=190.5),
    branch sweeping in from +x, branch seat at (101.6, 0, 127)."""
    body = Part.makeCylinder(48.26, LT_RUN + 76.2, V(0, 0, -38.1), V(0, 0, 1))
    el = place(libshape("Body", "PVCE3_90"), frame(V(0, 0, LT_ZC - 101.6), V(1, 0, 0), V(0, 0, 1)))
    s = body.fuse(el)
    s = s.cut(Part.makeCylinder(38.1, LT_RUN + 80, V(0, 0, -40), V(0, 0, 1)))
    s = s.cut(Part.makeCylinder(44.45, 38.1, V(0, 0, -38.1), V(0, 0, 1)))
    s = s.cut(Part.makeCylinder(44.45, 38.2, V(0, 0, LT_RUN), V(0, 0, 1)))
    return s
LT_SHAPE = None
def ltty33(O, up, lat):
    m = frame(V(O), lat, up)
    return place(LT_SHAPE, m), V(O) + V(up) * LT_RUN, V(O) + V(up) * LT_ZC + V(lat) * LT_LAT

def cap3(S, out):
    out = V(out); ex = V(0, 0, 1) if abs(out.z) < 0.9 else V(1, 0, 0)
    ex = ex - out * ex.dot(out)
    return place(libshape("Body005", "PVCE3"), frame(V(S), ex, out))

def zline_N(x):  # north arm: flow +X to Elbow002 seat at X 6426
    return 2210.0 + (6426.0 - x) * S3
def zline_S(x):  # south arm: flow -X to Elbow003 seat at X 6985
    return 2210.0 + (x - 6985.0) * S3

X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)

# ---------------------------------------------------------------- capture old shapes
OLD = {}
for n in ("SanitaryTee005", "Elbow005", "Elbow013", "Elbow015", "Wye005", "Elbow012",
          "ShowerElbow", "ShowerVentTee"):
    OLD[n] = world_shape("A", n)
for n in ("KitchenArmElbow", "KitchenWallTee"):
    OLD[n] = world_shape("K", n)
WYE_B = _wye33_ports(); w("3x3 wye branch seat (local):", WYE_B)
LT_SHAPE = ltty33_local()

def moved(shape, dz, dx=0.0):
    s = shape.copy(); s.translate(V(dx, 0, dz)); return s

# ================================================================ NORTH ARM (flow +X)
YN = 7448.3
# hall lavatory + tub: flat 3x2 long-turn TY, branch from -Y at X 6162
XH = 6162.0
O = V(XH + 152.4, YN, 0); O.z = zline_N(O.x - 82.5)
sh, U, B = combo32(O, -X, -Y); add("A", "HallCombo", sh)
pipe("A", "BldgDrainN1", V(6426, YN, 2210.0), O, 3)
HALL_B = B
# north WC: flat 3x3 long-turn TY, branch plane X 5870
XWN = 5870.0
O2 = V(XWN + LT_ZC, YN, 0); O2.z = zline_N(O2.x - LT_RUN / 2)
pipe("A", "BldgDrainN2", U, O2, 3)
sh, U2, B2 = ltty33(O2, -X, -Y); add("A", "NorthWCTY", sh)
# master lavatory: the old hall 3x2 LR tee + its top elbow, moved to X 4980.3 (top entry)
XM = 4980.3
O3 = V(XM + 152.4, YN, 0); O3.z = zline_N(O3.x - 82.5)
dx3 = XM - 6162.6; dz3 = O3.z - 2210.0
add("A", "MasterLavCombo", moved(OLD["SanitaryTee005"], dz3, dx3))
add("A", "MasterLavElbow", moved(OLD["Elbow005"], dz3, dx3))
pipe("A", "BldgDrainN3", U2, O3, 3)
U3 = O3 + (-X) * 165.1
CO_N = U3 + (-X) * 76.2
CO_N.z = U3.z + 76.2 * S3
pipe("A", "BldgDrainNEndNipple", U3, CO_N, 3)
add("A", "BldgDrainNEndCO", cap3(CO_N, -X))
w("north arm: hall combo d-seat X %.1f Z %.1f; north WC TY d-seat X %.1f Z %.1f; master combo d-seat X %.1f Z %.1f; end CO X %.1f"
  % (O.x, O.z, O2.x, O2.z, O3.x, O3.z, CO_N.x))

# ---- hall lavatory / tub branch (2 in.)
TRAP_T = V(6292, 6318, 2478.0)                       # tub trap outlet seat (fixed)
E12_S1 = V(6292, 6724, 0); E12_S1.z = TRAP_T.z - (E12_S1.y - TRAP_T.y) * S2
dz12 = E12_S1.z - 2494.9
add("A", "Elbow012", moved(OLD["Elbow012"], dz12))
pipe("A", "Straight011", TRAP_T, E12_S1, 2)
WB_old = V(6234, 6814, 2495.0)                       # wye branch seat (old)
dz5 = (E12_S1.z - 50.9 * S2) - WB_old.z
add("A", "Wye005", moved(OLD["Wye005"], dz5))
W_UP = V(6162, 6784, 2496.0 + dz5); W_DN = V(6162, 6918, 2494.0 + dz5)
E13_H = V(6159, 4346, W_UP.z + (W_UP.y - 4346) * S2)
dz13 = E13_H.z - 2517.0
add("A", "Elbow013", moved(OLD["Elbow013"], dz13))
pipe("A", "Straight012", E13_H, W_UP, 2)
pipe("A", "Straight013", V(6159, 4270, 2594.0 + dz13), V(6159, 4273, 2898.0), 2)
# side entry: HALL_B <- 2" nipple <- bottom 90 <- vertical <- top 90 <- Straight010
hb_h = HALL_B + (-Y) * 50.8
hb_h.z = HALL_B.z + 50.8 * S2
# bottom 90: flow comes down (-Z) and leaves +Y into the nipple
c_b = hb_h + (-Y) * 76.2
vs_b = c_b + Z * 76.2
sh, s2_, c_ = elbow(2, 90, vs_b, -Z, Y); add("A", "HallDropBottom", sh)
pipe("A", "HallDropNipple", s2_, HALL_B, 2)
# top 90 on the hall line
Y_T = c_b.y
T_H = V(XH, Y_T - 76.2, W_DN.z - (Y_T - 76.2 - W_DN.y) * S2)
sh, t_v, t_c = elbow(2, 90, T_H, Y, -Z); add("A", "HallDropTop", sh)
pipe("A", "Straight010", W_DN, T_H, 2)
pipe("A", "HallDrop", t_v, vs_b, 2)
w("hall: tub elbow dz %.1f, wye dz %.1f (branch seat Z %.1f), lav elbow dz %.1f, top 90 Z %.1f, drop %.0f mm"
  % (dz12, dz5, E12_S1.z - 50.9 * S2, dz13, T_H.z, (t_v - vs_b).Length))

# ---- north WC branch (3 in.) : closet bend Elbow010 fixed, h-seat (5870, 6844, 2470)
def wc_drop(B, key, pref, closet_h, jog=None):
    """B = TY branch seat; flow arrives +Y. Street connections between the fittings."""
    sw_h = B + (-Y) * 38.1                          # sweep's horizontal seat (street into TY)
    sw_c = sw_h + (-Y) * 101.6
    sw_v = sw_c + Z * 101.6
    sh, s2x, _ = elbow(3, 90, sw_v, -Z, Y); add(key, pref + "Sweep", sh)
    tp_v = sw_v + Z * 38.1                          # top 90 (street into the sweep)
    tp_c = tp_v + Z * 101.6
    tp_h = tp_c + (-Y) * 101.6
    sh, _, _ = elbow(3, 90, tp_h, Y, -Z); add(key, pref + "Top", sh)
    if jog is None:
        pipe(key, pref + "Run", closet_h, tp_h, 3)
    else:
        xa = jog                                     # WC line X
        eb_s = tp_h + (-Y) * 76.2                    # 45 (b) seat, 3" pipe to the top 90
        eb_s.z = tp_h.z + 76.2 * S3
        pipe(key, pref + "Run2", eb_s, tp_h, 3)
        dvec = V(xa - tp_h.x, 0, 0); dvec.normalize()
        diag = (dvec + (-Y)); diag.normalize()       # upstream direction along the jog
        sh, eb2, eb_c = elbow(3, 45, eb_s, Y * -1, diag)  # flow reversed is fine (symmetric)
        add(key, pref + "Jog45B", sh)
        ea_s = eb2 + diag * 38.1                     # street
        sh, ea2, ea_c = elbow(3, 45, ea_s, diag, -Y)
        add(key, pref + "Jog45A", sh)
        pipe(key, pref + "Run1", closet_h, ea2, 3)
        w("%s jog: 45 corners X %.1f / %.1f (WC line X %.1f)" % (pref, eb_c.x, ea_c.x, xa))
    w("%s: TY branch Z %.1f, top 90 Z %.1f, closet h-seat Z %.1f, fall over %.0f mm = %.1f mm"
      % (pref, B.z, tp_h.z, closet_h.z, (tp_h - closet_h).Length, closet_h.z - tp_h.z))
    return tp_h
wc_drop(B2, "A", "NorthWC", V(XWN, 6844, 2470.0))

# ---- master lavatory (2 in.): Elbow015 and Straight017 follow
ML_H = V(XM, 7375.0, 2490.0 + dz3)
E15_H = V(4980, 6512, ML_H.z + (ML_H.y - 6512) * S2)
dz15 = E15_H.z - 2422.0
add("A", "Elbow015", moved(OLD["Elbow015"], dz15))
pipe("A", "MasterLavRun", E15_H, ML_H, 2)
pipe("A", "Straight017", V(4980, 6411, 2499.0 + dz15), V(4980, 6414, 2804.0), 2)
w("master lav: top elbow h-seat Z %.1f, Elbow015 dz %.1f, vertical to the tee %.0f mm"
  % (ML_H.z, dz15, 2804.0 - 2499.0 - dz15))

# ================================================================ SOUTH ARM (flow -X)
YS = 7446.5
# hall WC: flat 3x3 long-turn TY; WC line X 7099.5 jogs east to the TY plane
O4 = V(7099.5 + 0.70711 * (42 + 38.1 + 42) - LT_ZC, YS, 0); O4.z = zline_S(O4.x + LT_RUN / 2)
pipe("A", "WyeRunS", V(6985, YS, 2210.0), O4, 3)
sh, U4, B4 = ltty33(O4, X, -Y); add("A", "HallWCTY", sh)
wc_drop(B4, "A", "HallWC", V(7099.5, 6133, 2475.0), jog=7099.5)
# master shower: flat 3x2 LR, branch at X 7440
O5 = V(7440.0 - 152.4, YS, 0); O5.z = zline_S(O5.x + 82.5)
pipe("A", "ShowerCloseNipple", U4, O5, 3)
sh, U5, B5 = combo32(O5, X, -Y); add("A", "ShowerComboTee", sh)
SE_H = V(7440, 6461, B5.z + (B5.y - 6461) * S2)
dzse = SE_H.z - 2210.0
add("A", "ShowerElbow", moved(OLD["ShowerElbow"], dzse))
pipe("A", "ShowerRun", SE_H, B5, 2)
dzvt = -50.0 * S2
add("A", "ShowerVentTee", moved(OLD["ShowerVentTee"], dzvt))
pipe("A", "ShowerDrop", V(7440, 6385, 2286.0 + dzse), V(7440, 6385, 2464.0 + dzvt), 2)
pipe("A", "ShowerArm", V(7440, 6486, 2515.0), V(7440, 6436, 2515.0 + dzvt), 2)
pipe("A", "ShowerVent", V(7440, 6385, 2553.0 + dzvt), V(7440, 6385, 5300.0), 2)
w("hall WC TY d-seat X %.1f; shower combo d-seat X %.1f (close nipple %.1f); shower elbow dz %.1f"
  % (O4.x, O5.x, O5.x - U4.x, dzse))

# ---- kitchen: rolled 3x3 wye at the end of the building drain
XK = 13168.0                                          # clears the AddOn joist (13216) and the main joist at 12992-13030
ZK = 2407.0                                          # 60 deg bend corner height: 3 in. clears the sill (Z 2362)
# solve the wye origin so the 60's corner lands on (XK, *, ZK)
ex_k = (Y + Z); ex_k.normalize()
ox = 12857.0
for _ in range(20):
    Ok = V(ox, YS, zline_S(ox + 120.6))
    _, Uk, Bk, bout = wye33(Ok, X, ex_k)
    t = 2.0 * (ZK - Bk.z)                             # seat -> corner along bout (bout.z = 0.5)
    ox += XK - (Bk.x + bout.x * t)
tn = t - 58.66
sh, Uk, Bk, bout = wye33(Ok, X, ex_k); add("A", "KitchenWye", sh)
S60 = Bk + bout * tn
pipe("A", "KitchenWyeNipple", Bk, S60, 3)
sh, K60_1, K60_c = elbow(3, 60, S60, bout, Y); add("A", "Kitchen60", sh)   # leg toward +Y (flow reversed: symmetric)
pipe("A", "BldgDrainS1", U5, V(8370, YS, zline_S(8370)), 3)
pipe("A", "BldgDrainS2", V(8370, YS, zline_S(8370)), Ok, 3)
CO_S = Uk + X * 76.2
CO_S.z = Uk.z + 76.2 * S3
pipe("A", "BldgDrainSEndNipple", Uk, CO_S, 3)
add("A", "BldgDrainSEndCO", cap3(CO_S, X))
w("kitchen wye d-seat X %.1f Z %.1f; branch nipple %.1f mm; 60 corner (%.1f, %.1f, %.1f); 60 +Y seat Y %.1f; end CO X %.1f"
  % (Ok.x, Ok.z, tn, K60_c.x, K60_c.y, K60_c.z, K60_1.y, CO_S.x))

# ---- 4 in. sewer: from the tee to the wall at 1/8 in./ft
pipe("A", "Straight", V(6706, 7620, 1616.0), V(6706, 7925, 1616.0 - 305 * S3), 4)

# ================================================================ ADDON KITCHEN (DrainAddOn)
TRAP_K = V(13850.9, 13726.0, 3079.7)
AE_S1 = V(14607.8, 13726.0, TRAP_K.z - (14607.8 - TRAP_K.x) * S2)
dzae = AE_S1.z - 3079.7
add("K", "KitchenArmElbow", moved(OLD["KitchenArmElbow"], dzae))
pipe("K", "KitchenTrapArm", TRAP_K, AE_S1, 2)
AE_S2 = V(14684.0, 13802.2, AE_S1.z)
TB = V(14684.0, 13929.0, AE_S2.z - (13929.0 - 13802.2) * S2)
dzt = TB.z - 3079.7
add("K", "KitchenWallTee", moved(OLD["KitchenWallTee"], dzt))
pipe("K", "KitchenArmToWall", AE_S2, TB, 2)
pipe("K", "KitchenVentRiser", V(14684, 14005, 3118.0 + dzt), V(14684, 14005, 5130.0), 2)
# 3 in. run from the 60 bend back to the increaser
INC = V(XK, 13868.8, K60_1.z + (13868.8 - K60_1.y) * S3)
pipe("K", "KitchenRun3", INC, K60_1, 3)
add("K", "KitchenIncreaser", place(libshape("Body008", "PVCE2_3"), frame(INC, X, -Y)))
RE_S2 = V(XK, 14005.0 - 76.2, INC.z + 60.0 * S2)
pipe("K", "KitchenRunJoin", RE_S2, INC, 2)
RE_S1 = V(XK + 76.2, 14005.0, RE_S2.z)
sh, _, _ = elbow(2, 90, RE_S1, -X, -Y); add("K", "KitchenRunElbow", sh)
FE_S2 = V(14684.0 - 76.2, 14005.0, RE_S1.z + (14684.0 - 76.2 - RE_S1.x) * S2)
pipe("K", "KitchenFloorRun", FE_S2, RE_S1, 2)
FE_V = V(14684.0, 14005.0, FE_S2.z + 76.2)
sh, _, _ = elbow(2, 90, FE_V, -Z, -X); add("K", "KitchenFloorElbow", sh)
pipe("K", "KitchenWallDrop", FE_V, V(14684, 14005, 3029.0 + dzt), 2)
for jx in (14473.5, 14067.0, 13661.0, 13254.5):
    w("kitchen floor run at AddOn joist X %.0f: centre Z %.1f (hole zone 2445-2508)" % (jx, RE_S1.z + (jx - RE_S1.x) * S2))
w("kitchen: arm elbow dz %.1f, wall tee dz %.1f, floor elbow Z %.1f, increaser Z %.1f, 3in at Y 7988 Z %.1f"
  % (dzae, dzt, FE_V.z - 76.2, INC.z, K60_1.z + (7988 - K60_1.y) * S3))

# ================================================================ slope table
w("\nPIPE SLOPES (required: 2in 1/4 in/ft = 2.08 %, 3in+ 1/8 in/ft = 1.04 %)")
bad = 0
for n, a, b, sz in PIPES:
    dz = abs(a.z - b.z); hz = math.hypot(a.x - b.x, a.y - b.y)
    if hz < 1e-6 or dz / hz > 1.0:
        w("  %-22s %s in. vertical  L %.0f" % (n, sz, (a - b).Length)); continue
    pc = 100 * dz / hz; req = 2.083 if sz == 2 else 1.042
    ok = pc >= req - 0.005 or n in ("KitchenWyeNipple",)
    if not ok: bad += 1
    w("  %-22s %s in. L %6.0f  slope %5.2f %%  %s" % (n, sz, hz, pc, "ok" if ok else "LOW"))
w("pipes below the required slope:", bad)

# ================================================================ apply
REMOVE = {"A": ["SanitaryTee005", "Elbow005", "SanitaryTee006", "Elbow009", "Straight008",
                "SanitaryTee008", "Elbow014", "Straight016", "CleanoutCap001", "Straight015",
                "Straight007", "WyeRunN", "WyeRunS", "SanitaryTee004", "Elbow004", "Straight009",
                "Straight019", "BuildingDrainExt", "KitchenComboTee", "KitchenDrop", "KitchenElbow",
                "KitchenRunExt", "BuildingDrainEndNipple", "BuildingDrainEndCO", "ShowerRun",
                "ShowerComboTee", "ShowerDrop", "ShowerArm", "ShowerVent", "ShowerVentTee",
                "ShowerElbow", "Elbow012", "Straight011", "Wye005", "Straight012", "Straight010",
                "Elbow013", "Straight013", "Elbow015", "Straight017", "Straight"],
          "K": ["Straight004", "KitchenTrapArm", "KitchenArmElbow", "KitchenWallTee", "KitchenArmToWall",
                "KitchenVentRiser", "KitchenWallDrop", "KitchenFloorElbow", "KitchenFloorRun",
                "KitchenRunElbow", "KitchenRunJoin"]}
for key in ("A", "K"):
    doc, M, Mi = DOCS[key]
    asm = doc.getObject("Assembly")
    gone = set(REMOVE[key]) | set(NEW[key])
    jg = [o for o in doc.Objects if o.TypeId == "Assembly::JointGroup"]
    for g in jg:
        for j in list(g.Group):
            refs = []
            for p in ("Reference1", "Reference2"):
                v = getattr(j, p, None)
                if v and v[0] is not None:
                    refs.append(v[0].Name)
                    for sub in (v[1] if len(v) > 1 else []):
                        refs.append(str(sub).split(".")[0])
            if any(r in gone for r in refs):
                w("joint removed (%s): %s %s" % (key, j.Name, refs)); doc.removeObject(j.Name)
    for n in sorted(gone):
        o = doc.getObject(n)
        if o is not None:
            doc.removeObject(n)
    for n, shp in NEW[key].items():
        s = shp.copy(); s.transformShape(Mi)
        f = doc.addObject("Part::Feature", n); f.Shape = s; f.Label = n
        if f.Name != n: w("NAME CLASH", n, "->", f.Name)
        asm.addObject(f); f.Visibility = True
    doc.recompute()
    w("%s: removed %d, baked %d" % (doc.Name, len([n for n in REMOVE[key] if n not in NEW[key]]), len(NEW[key])))
if SAVE:
    da.save(); dk.save(); w("SAVED")
rep.close()
