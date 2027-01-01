# -*- coding: utf-8 -*-
"""Trim the master-bath toilet arm so it seats in its closet 90.

Straight008 (label Straight020) is the 3" arm from the master WC closet 90
(Elbow010, label Elbow018) east to the north run. move_toilet_drains2.py slid
the closet 90 104.9 mm east to sit under the toilet, but never shortened the
arm. Its west end ran 105 mm through the elbow and stuck out of the bend.

This keeps the arm's east end fixed and moves its west end to the elbow's
horizontal socket seat. The arm is an owned copy, so setting its length
touches only this instance. Saved headless (freecadcmd, SAVE=1). Then graft
the GuiDocument back with Drain/graft_guidoc.py.
"""
import os, FreeCAD as App, Part
R = "/home/joee/github/alieniron/home-cad/"
SAVE = os.environ.get("SAVE", "0") == "1"
rep = open(R + "Drain/fix_master_wc_arm_report.txt", "w")
d = App.openDocument(R + "Drain/DrainAssembly.FCStd")
el, st = d.getObject("Elbow010"), d.getObject("Straight008")
assert st.LinkCopyOnChange == "Owned"

def circ(o, r):
    s = Part.getShape(o, "", transform=True); out = []
    for e in s.Edges:
        if isinstance(e.Curve, Part.Circle) and abs(e.Curve.Radius - r) < 0.3:
            c = App.Vector(e.Curve.Center)
            if not any((c - p).Length < 0.5 for p in out): out.append(c)
    return out

ends = circ(st, 38.1)                                    # arm bore, both ends
west = min(ends, key=lambda c: (c - el.Placement.Base).Length)
east = max(ends, key=lambda c: (c - el.Placement.Base).Length)
# elbow seat on the arm side = a bore circle (38.1) that lies on the arm axis
axis = east - west; axis.normalize()
seat = min(circ(el, 38.1), key=lambda c: ((c - west) - axis * (c - west).dot(axis)).Length)
L = (east - seat).dot(axis)
rep.write("arm west end %s east end %s, elbow seat %s\n" % (west, east, seat))
rep.write("old length %.1f, new length %.1f, trim %.1f\n" % (st.LinkedObject.Tip.Length.Value, L, (seat - west).dot(axis)))
pl = st.Placement
st.Placement = App.Placement(pl.Base + axis * (seat - west).dot(axis), pl.Rotation)
pad = st.LinkedObject.Tip
pad.setExpression("Length", None); pad.Length = L
pad.touch(); st.LinkedObject.touch(); d.recompute([pad, st.LinkedObject], True, True)
e2 = circ(st, 38.1)
rep.write("new ends %s\n" % e2)
if SAVE:
    d.save(); rep.write("SAVED\n")
rep.close()
