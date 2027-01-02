# -*- coding: utf-8 -*-
"""Combustion air for the utility room (plumbing plan fix 7): two 8 in. round
galvanized ducts from outdoors, one high and one low, each its own duct
(MRC G2407.6.1).

Both pass through the 6 in. east foundation wall (Y 7772.6-7925) at the south
end of the utility room, above grade under the AddOn floor, run east a short way
and then south under the AddOn beside the house wall, and rise past the AddOn's
south wall (X 15313) into a screened gooseneck, open end down, 24 in. above
grade. Inside, the high duct ends in the top 12 in. of the room; the low duct
turns down beside the laundry drain and ends within 12 in. of the floor.
The two runs never cross: the north duct (high) turns south farther from the
house than the south duct (low).

Also builds the Softener-Generic library part and places it (with the
combustion-air part) in Basement/Basement.FCStd's Assembly, in world coords
(Basement is grounded at the House origin).

Run OFFSCREEN so GuiDocument.xml survives:
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD /abs/Basement/build_combustion_air.py
"""
import os, runpy, math, traceback
import FreeCAD as App, Part
R = "/home/joee/github/alieniron/home-cad"
V = App.Vector
IN = 25.4
rep = open(os.path.join(R, "Basement/combustion_air_report.txt"), "w", buffering=1)
def P(*a): rep.write(" ".join(str(x) for x in a) + "\n"); rep.flush()

OD = 8 * IN                  # 8 in. duct (use 9 in. if the 80k furnace stays)
WALLT = 1.5                  # drawn wall (real: 26 ga)
BEND = 1.0 * OD              # elbow centreline radius
FLOOR = 101.6
Z_RUN = 2120.0               # through the wall and under the AddOn: 5 in. over grade (1880), 4 in. under the ledger (2318)
X_HI, X_LO = 11330.0, 11580.0
Y_HI, Y_LO = 8480.0, 8200.0  # run lines under the AddOn
X_RISE = 15700.0             # risers, past the AddOn south wall (X 15313)
Z_TOP = 2750.0
Z_OPEN = 2490.0              # gooseneck open end, 24 in. above grade
HOOK = 2 * BEND

DUCTS = {
    "AirHigh": [V(X_HI, 7600, Z_RUN), V(X_HI, Y_HI, Z_RUN), V(X_RISE, Y_HI, Z_RUN),
                V(X_RISE, Y_HI, Z_TOP), V(X_RISE + HOOK, Y_HI, Z_TOP), V(X_RISE + HOOK, Y_HI, Z_OPEN)],
    "AirLow": [V(X_LO, 7540, FLOOR + 200), V(X_LO, 7540, Z_RUN), V(X_LO, Y_LO, Z_RUN), V(X_RISE, Y_LO, Z_RUN),
               V(X_RISE, Y_LO, Z_TOP), V(X_RISE + HOOK, Y_LO, Z_TOP), V(X_RISE + HOOK, Y_LO, Z_OPEN)],
}


def path(pts, rb):
    """Polyline with every corner replaced by a tangent arc of radius rb."""
    edges, cur = [], pts[0]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        din = (b - a); din.normalize()
        dout = (c - b); dout.normalize()
        s, e = b - din * rb, b + dout * rb
        ctr = s + dout * rb
        m = (s - ctr) + (e - ctr); m.normalize()
        if (s - cur).Length > 1e-6:
            edges.append(Part.LineSegment(cur, s).toShape())
        edges.append(Part.Arc(s, ctr + m * rb, e).toShape())
        cur = e
    edges.append(Part.LineSegment(cur, pts[-1]).toShape())
    return Part.Wire(edges)


def tube(pts, r_out, r_in):
    w = path(pts, BEND)
    d0 = pts[1] - pts[0]; d0.normalize()
    def sweep(r):
        prof = Part.Wire(Part.makeCircle(r, pts[0], d0))
        return w.makePipeShell([prof], True, False)
    outer = sweep(r_out)
    try:
        t = outer.cut(sweep(r_in))
        if t.isValid() and t.Volume > 0:
            return t
    except Exception:
        pass
    return outer


def disk(c, n, r, t=3.0):
    n = V(n); n.normalize()
    return Part.makeCylinder(r, t, c - n * (t / 2), n)


try:
    # ---------- softener library part ----------
    SG = runpy.run_path(os.path.join(R, "Library/Softener-Generic/build_softener.py")); P("softener built")
    sdoc = App.openDocument(os.path.join(R, "Library/Softener-Generic/Softener-Generic.FCStd"))
    # ---------- combustion-air part ----------
    OUT = os.path.join(R, "Basement/CombustionAir.FCStd")
    cdoc = App.openDocument(OUT) if os.path.exists(OUT) else App.newDocument("CombustionAir")
    for n in [o.Name for o in cdoc.Objects]:
        if cdoc.getObject(n) is not None:
            cdoc.removeObject(n)
    part = cdoc.addObject("App::Part", "Part"); part.Label = "CombustionAir"
    galv, screen = (0.74, 0.76, 0.78), (0.30, 0.31, 0.33)
    feats = []
    def add(name, shape, color):
        f = cdoc.addObject("Part::Feature", name); f.Shape = shape; part.addObject(f); feats.append((f, color))
    for name, pts in DUCTS.items():
        add(name, tube(pts, OD / 2, OD / 2 - WALLT), galv)
        # screened / grilled open ends
        add(name + "_HoodScreen", disk(pts[-1], pts[-1] - pts[-2], OD / 2 + 8), screen)
        add(name + "_RoomGrille", disk(pts[0], pts[0] - pts[1], OD / 2 + 12), screen)
        # foundation sleeve
        x = pts[0].x
        add(name + "_Sleeve", Part.makeCylinder(OD / 2 + 12, 152.4, V(x, 7772.6, Z_RUN), V(0, 1, 0)).cut(
            Part.makeCylinder(OD / 2, 152.4, V(x, 7772.6, Z_RUN), V(0, 1, 0))), screen)
    if App.GuiUp:
        part.Visibility = True; part.ViewObject.Visibility = True
        for f, c in feats:
            f.Visibility = True; f.ViewObject.Visibility = True; f.ViewObject.ShapeColor = c
    cdoc.recompute()
    cdoc.saveAs(OUT)
    Part.makeCompound([f.Shape for f, c in feats]).exportStep(os.path.join(R, "Basement/CombustionAir.step"))
    for f, c in feats:
        b = f.Shape.BoundBox
        P("%-22s vol %.0f  X[%.0f,%.0f] Y[%.0f,%.0f] Z[%.0f,%.0f]" % (f.Name, f.Shape.Volume, b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))

    # ---------- place both in the Basement ----------
    bas = App.openDocument(os.path.join(R, "Basement/Basement.FCStd"))
    asm = bas.getObject("Assembly")
    # softener: link rotated -90 about Z (local +X -> world -Y, front faces south, +X),
    # its back 1 in. off the utility room's north wall (partition face X 6618.6),
    # resin tank centre at world (6860, 5982), brine tank on its east side, clear
    # of the door swing (Y <= 5537) and the sewer stack (Y >= 7029)
    NORTH_FACE = 6618.6
    sbase = V(NORTH_FACE + 25.4, 5982.0 + SG["RCX"], FLOOR)
    SROT = App.Rotation(V(0, 0, 1), -90)
    JOBS = [("Softener", sdoc.getObject("Part"), App.Placement(sbase, SROT)),
            ("CombustionAir", cdoc.getObject("Part"), App.Placement())]
    for name, lp, pl in JOBS:
        if bas.getObject(name) is not None:
            bas.removeObject(name)
        lnk = bas.addObject("App::Link", name)
        lnk.LinkedObject = lp; lnk.Label = name; lnk.Placement = pl
        if asm is not None:
            asm.addObject(lnk)
        lnk.Visibility = True
        if App.GuiUp and lnk.ViewObject is not None:
            lnk.ViewObject.Visibility = True
    P("recompute errors:", bas.recompute())
    bas.save(); P("Basement saved")
    for name, lp, pl in JOBS:
        o = bas.getObject(name)
        sh = Part.makeCompound([c.Shape for c in o.LinkedObject.Group]).copy()
        sh.transformShape(o.Placement.Matrix)
        b = sh.BoundBox
        P("%-14s X[%.1f,%.1f] Y[%.1f,%.1f] Z[%.1f,%.1f]" % (name, b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
    P("GuiUp", App.GuiUp); P("DONE")
except Exception:
    P(traceback.format_exc())
rep.close()
os._exit(0)
