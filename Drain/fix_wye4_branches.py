# -*- coding: utf-8 -*-
"""Clean up the 4" double wye (Wye4) in Drain/DrainAssembly.FCStd.

The wye sits on the 4" sewer tee. Its top goes to the main vent (Elbow010 ->
3" vent stack). Its two 45-degree branches carry the 3" building drain runs
that go north and south along the east (wet) wall.

What was wrong
  * The two 3" 45-degree elbows on the branches (labels Elbow004 north,
    Elbow005 south) were App::Links with LinkCopyOnChange='Enabled' pointing
    straight at the PVC library Elbow body. That body's own configuration is
    PVCE3_11, so both links drew an 11.25-degree elbow even though their Part
    property says PVCE3_45. Their joints also mated a hub mouth to the
    expander seat, so they sat crooked and short of the runs.
  * The north run is at Z 2245 and the south run at Z 2173 (world), so one
    elbow position can't meet both.
  * The wye's top socket (4") held the 3" vent elbow with no 4x3 bushing.

What this script does
  1. Makes the two elbows OWNED copies configured PVCE3_45. Toggling Part on an
     owned link changes only its own copy, never the library body or any other
     instance.
  2. Places each elbow on its expander face: inlet along the 45-degree branch,
     outlet horizontal toward its run.
  3. Adds a 3" stub along a 45 only where the elbow outlet would land below
     that side's run (none needed once the south run is raised).
  4. Adds a 3" pipe from each elbow outlet to the tee of its run.
  5. Adds a 4x3 expander (bushing) in the wye's top socket under Elbow010.
  6. Restores the symmetric layout of the original assembly (3ad658d), with
     both runs at the elbow outlet height, Z ~2210. A c118961 re-chain had
     mated the north expander's seat end to the wye's socket mouth, so it
     stuck out one socket depth. It also mated the south elbow inside its
     expander. Together these pushed the north run up ~35 mm and the south run
     down ~37 mm, so drainage from the south would have run uphill into the
     wye. This step seats the north expander in its socket, lowers the north
     run with every branch, trap and vent riser on it, and raises the south
     run with the hall WC branch.
  7. Suppresses the 5 joints that encoded the wrong mates
     (Joint014/015/016/018/020).
     The new parts are placed, not jointed, like the other scripted drains.

Every new PVC part is an owned copy (LinkCopyOnChange='Owned'), so editing one
never changes the library or another instance. Never change the Part enum of a
link whose LinkCopyOnChange is 'Enabled': it is still live-bound to the library.

Saved headlessly (freecadcmd, SAVE=1): the GUI save mangles this assembly's
joint element references. The GuiDocument.xml is grafted back afterwards by
Drain/graft_guidoc.py, which also adds view-provider entries for the new parts.
Coordinates: assembly-local; world = (6706 - z, 7925 - x, 1613 + y).
"""
import os, json, FreeCAD as App, Part
R = "/home/joee/github/alieniron/home-cad"
SAVE = os.environ.get("SAVE", "0") == "1"
V = App.Vector
rep = open(os.path.join(R, "Drain/fix_wye4_report.txt"), "w")
def w(*a):
    rep.write(" ".join(str(x) for x in a) + "\n"); rep.flush()

def L2W(p): return V(6706 - p.z, 7925 - p.x, 1613 + p.y)
def W2L(p): return V(7925 - p.y, p.z - 1613, 6706 - p.x)
def unit(v): v = V(v); v.normalize(); return v
def fmt(p): return "(%.1f,%.1f,%.1f)" % (p.x, p.y, p.z)

d = App.openDocument(os.path.join(R, "Drain/DrainAssembly.FCStd"))
lib = App.openDocument(os.path.join(R, "Library/PVC-SCH40/PVC-SCH40.FCStd"))
asm = d.getObject("Assembly")
LIB_ELBOW_CFG = lib.getObject("Body").Part
w("library Elbow body config before:", LIB_ELBOW_CFG)

def shape(o): return Part.getShape(o, "", needSubElement=False, transform=True)

# ---------- snapshot for the before/after check ----------
def snapshot():
    s = {}
    for o in d.Objects:
        if o.TypeId == "App::Link":
            s[o.Name] = [round(x, 3) for x in list(o.Placement.Base) + list(o.Placement.Rotation.Q)]
    return s
before = snapshot()
jrefs_before = {}
for o in d.Objects:
    if hasattr(o, "Reference1"):
        jrefs_before[o.Name] = (str(o.Reference1), str(o.Reference2), getattr(o, "Suppressed", None))

# ---------- helpers ----------
def own(lk, cfg):
    """Turn a link into an owned copy configured cfg (only this instance changes)."""
    lk.LinkCopyOnChange = "Owned"
    d.recompute()
    opts = list(lk.getEnumerationsOfProperty("Part"))
    other = [o for o in opts if o != cfg][0]
    lk.Part = other; d.recompute()
    lk.Part = cfg; d.recompute()

def import_owned(bodyname, name, label, cfg):
    lk = d.addObject("App::Link", name); lk.Label = label
    lk.LinkedObject = lib.getObject(bodyname)
    own(lk, cfg)
    asm.addObject(lk)
    return lk

def set_pad_len(lk, L):
    body = lk.LinkedObject; pad = body.Tip
    pad.setExpression("Length", None); pad.Length = float(L)
    pad.touch(); body.touch(); d.recompute()

def circles(sh):
    out = []
    for e in sh.Edges:
        c = e.Curve
        if isinstance(c, Part.Circle):
            out.append((V(c.Center), round(c.Radius, 1)))
    return out

def ports(sh, rpipe):
    """Socket ports of a fitting: (mouth, outward axis). A seat has a bore circle
    (radius < rpipe-3) at the same centre; a mouth has only the socket circle."""
    cs = circles(sh)
    sock = [c for c, r in cs if abs(r - rpipe) < 0.4]
    bore = [c for c, r in cs if r < rpipe - 3]
    pts = []
    for c in sock:
        if not any((c - p).Length < 0.5 for p in pts): pts.append(c)
    seats = [c for c in pts if any((c - b).Length < 0.5 for b in bore)]
    mouths = [c for c in pts if c not in seats]
    res = []
    for m in mouths:
        s = min(seats, key=lambda x: (x - m).Length)
        res.append((m, unit(m - s), (m - s).Length))
    return res

def rot_from_frames(s1, s2, t1, t2):
    def fr(a, b):
        e1 = unit(a); e2 = b - e1 * (b.dot(e1)); e2.normalize(); return e1, e2, e1.cross(e2)
    S = fr(s1, s2); T = fr(t1, t2)
    m = App.Matrix()
    for i in range(3):
        for j in range(3):
            val = sum(T[k][i] * S[k][j] for k in range(3))
            setattr(m, "A%d%d" % (i + 1, j + 1), val)
    return App.Rotation(m)

def straight(name, label, start, dirv, L):
    lk = import_owned("Body006", name, label, "PVCE3")
    lk.Placement = App.Placement(start, App.Rotation(V(1, 0, 0), unit(dirv)))
    set_pad_len(lk, L)
    sh = shape(lk); cs = [c for c, r in circles(sh) if abs(r - 44.4) < 0.5]
    w("  %s len %.1f ends %s" % (label, L, " ".join(fmt(L2W(c)) for c in cs)))
    return lk

# ---------- 1. elbows -> owned PVCE3_45 ----------
SIDES = {  # elbow, expander, tee seat (world), run direction (world), run Z (world)
    "N": dict(elbow="Elbow002", exp="Expander002", teeseat=V(6314.9, 7448.3, 2245.0), dirw=V(-1, 0, 0)),
    "S": dict(elbow="Elbow003", exp="Expander001", teeseat=V(7024.1, 7446.9, 2173.2), dirw=V(1, 0, 0)),
}
WYE_C = W2L(V(6705.4, 7447.0, 2050.0))
# south run and everything hanging on it (object Names): tee, run, base tee and
# cleanout, hall WC 90, arm and closet elbow
SOUTH_CHAIN = ["SanitaryTee004", "Straight019", "BaseSanTee", "BaseCleanout", "Elbow004", "Straight009", "Elbow011"]
for k, sd in SIDES.items():
    el = d.getObject(sd["elbow"])
    w("%s elbow %s (%s) LinkCopyOnChange=%s Part=%s" % (k, el.Name, el.Label, el.LinkCopyOnChange, el.Part))
    own(el, "PVCE3_45")
    el.Placement = App.Placement()
    pr = ports(shape(el), 44.4)
    ang = 180 - pr[0][1].getAngle(pr[1][1]) * 180 / 3.141592653589793
    w("  owned bend angle = %.2f deg, sockets %.1f mm deep" % (ang, pr[0][2]))
    sd["eports"] = pr

w("library Elbow body config after owning:", lib.getObject("Body").Part)

# ---------- 2-4. place elbows, stubs and runs ----------
# North expander: its joint (Joint020) mated its seat end to the wye's socket
# MOUTH, so it stuck out one socket depth. Seat it in the socket like the south one.
exn = d.getObject("Expander002")
c57 = sorted([c for c, r in circles(shape(exn)) if abs(r - 57.2) < 0.3], key=lambda c: (c - WYE_C).Length)
wye_n_seat = W2L(V(6561.8, 7446.9, 2116.5))
mv = wye_n_seat - c57[0]
exn.Placement = App.Placement(exn.Placement.Base + mv, exn.Placement.Rotation)
w("N expander moved %.1f mm into its socket" % mv.Length)
# North run and everything hanging on it: every part wholly north of X 6420
# (world): the north tee, the 3" run, the master WC and both lavatory and tub
# branches with their traps and vent risers, and the north cleanout.
NORTH_CHAIN = []
for o in asm.Group:
    if o.TypeId in ("App::Link", "Part::Feature") and o.Visibility:
        bb = shape(o).BoundBox
        if 6706 - bb.ZMin < 6420:          # world XMax < 6420
            NORTH_CHAIN.append(o.Name)
w("north chain:", ", ".join(d.getObject(n).Label for n in NORTH_CHAIN))
CHAIN = {"N": NORTH_CHAIN, "S": SOUTH_CHAIN}
for k, sd in SIDES.items():
    ex = d.getObject(sd["exp"]); el = d.getObject(sd["elbow"])
    cs = [c for c, r in circles(shape(ex)) if abs(r - 38.1) < 0.3]
    F = max(cs, key=lambda c: (c - WYE_C).Length)          # expander outer face
    a = unit(F - WYE_C); a = unit(a - V(0, 0, 0))
    # exact branch axis from the expander's two 38.1 circles
    c2 = min(cs, key=lambda c: (c - WYE_C).Length); a = unit(F - c2) if (F - c2).Length > 0.5 else a
    dloc = unit(W2L(sd["dirw"]) - W2L(V(0, 0, 0)))
    (m1, n1, dep1), (m2, n2, dep2) = sd["eports"]
    # inlet = the port whose axis can face -a with the outlet facing dloc (either works for a symmetric elbow)
    rot = rot_from_frames(n1, n2, -a, dloc)
    # outlet mouth with zero stub:
    base0 = F - rot.multVec(m1)
    out0 = base0 + rot.multVec(m2)
    zt = W2L(sd["teeseat"]).y
    dz = out0.y - zt
    if abs(dz) > 0.3:
        for nm in CHAIN[k]:
            o = d.getObject(nm)
            o.Placement = App.Placement(o.Placement.Base + V(0, dz, 0), o.Placement.Rotation)
        w("%s run moved %+.1f mm (%d parts)" % (k, dz, len(CHAIN[k])))
        sd["teeseat"] = sd["teeseat"] + V(0, 0, dz); zt = W2L(sd["teeseat"]).y
    stub = max(0.0, (zt - out0.y) / a.y)
    w("%s face %s branch axis(world) %s out0 Z %.1f target Z %.1f -> stub %.1f mm" % (
        k, fmt(L2W(F)), fmt(L2W(F + a) - L2W(F)), L2W(out0).z, L2W(V(0, zt, 0)).z if False else 1613 + zt, stub))
    if stub < 0:
        raise SystemExit("negative stub on side %s" % k)
    el.Placement = App.Placement(base0 + a * stub, rot)
    out = el.Placement.multVec(m2); outseat = out - rot.multVec(n2) * dep2
    inm = el.Placement.multVec(m1); inseat = inm - rot.multVec(n1) * dep1
    w("  elbow in mouth %s out mouth %s" % (fmt(L2W(inm)), fmt(L2W(out))))
    # 45 stub: from the expander face into the elbow inlet seat
    if stub > 5:
        straight("WyeStub" + k, "WyeStub" + k, F, a, (inseat - F).Length)
    # horizontal run: from the elbow outlet seat to the tee seat
    ts = W2L(sd["teeseat"])
    miss = (ts - outseat) - dloc * ((ts - outseat).dot(dloc))
    w("  run alignment miss %.2f mm" % miss.Length)
    straight("WyeRun" + k, "WyeRun" + k, outseat, dloc, (ts - outseat).dot(dloc))

# ---------- 5. 4x3 bushing in the wye's top socket ----------
src = d.getObject("Expander001")             # south branch expander: seat->mouth along its branch
scs = sorted([c for c, r in circles(shape(src)) if abs(r - 57.2) < 0.3], key=lambda c: (c - WYE_C).Length)
s_seat, s_mouth = scs[0], scs[-1]
fcs = [c for c, r in circles(shape(src)) if abs(r - 38.1) < 0.3]
s_face = max(fcs, key=lambda c: (c - WYE_C).Length)
top_seat = W2L(V(6705.4, 7447.3, 2176.0)); top_mouth = W2L(V(6705.4, 7447.7, 2226.8))
el10 = d.getObject("Elbow006")              # label Elbow010: vent elbow on the wye top
e10m = [m for m, n, dep in ports(shape(el10), 44.4) if (m - top_mouth).Length < 20]
w("Elbow010 inlet mouth", fmt(L2W(e10m[0])) if e10m else "not found")
bt = import_owned("Body008", "ExpanderTop", "ExpanderTop", "PVCE3_4")
r = App.Rotation(unit(s_mouth - s_seat), unit(top_mouth - top_seat))
face_off = (s_face - s_seat)
new_face = top_seat + r.multVec(face_off)
shift = (e10m[0] - new_face) if e10m else V(0, 0, 0)
ax = unit(top_mouth - top_seat); shift = ax * shift.dot(ax)
M = App.Placement(top_seat + shift, r).multiply(App.Placement(-s_seat, App.Rotation())).multiply(src.Placement)
bt.Placement = M
w("ExpanderTop face %s (shift %.1f mm)" % (fmt(L2W(new_face + shift)), shift.Length))

# ---------- 6. suppress the joints of the old elbows ----------
for jn in ("Joint014", "Joint015", "Joint016", "Joint018", "Joint020"):
    j = d.getObject(jn)
    if j is not None:
        j.Suppressed = True
        w("suppressed", jn, j.Label)

d.recompute()
after = snapshot()
moved = [n for n in before if n in after and before[n] != after[n] and n not in ["Elbow002", "Elbow003", "Expander002"] + NORTH_CHAIN + SOUTH_CHAIN]
w("links moved besides the two elbows:", moved)
w("library Elbow body config at end:", lib.getObject("Body").Part, "(was %s)" % LIB_ELBOW_CFG)
for o in d.Objects:
    if hasattr(o, "Reference1") and o.Name in jrefs_before:
        now = (str(o.Reference1), str(o.Reference2), getattr(o, "Suppressed", None))
        if now[:2] != jrefs_before[o.Name][:2]:
            w("JOINT REF CHANGED", o.Name, jrefs_before[o.Name][:2], "->", now[:2])
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
w("objects in error:", bad)

if SAVE:
    for o in asm.Group:
        if o.TypeId == "App::Link":
            o.Visibility = True
            if App.GuiUp and o.ViewObject is not None: o.ViewObject.Visibility = True
    out = os.environ.get("OUT")
    if out: d.saveAs(out)
    else: d.save()
    w("SAVED %s GuiUp=%s" % (out or "in place", App.GuiUp))
else:
    w("DRYRUN (not saved) GuiUp=%s" % App.GuiUp)
w("DONE")
rep.close()
