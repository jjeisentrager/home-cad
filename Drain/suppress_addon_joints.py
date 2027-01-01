# -*- coding: utf-8 -*-
"""Stop the AddOn kitchen drain from flying apart when it is recomputed.

Drain/DrainAddOn.FCStd holds its parts where they belong (trap under the sink,
the run level in the AddOn floor), but its 12 Fixed joints disagree with those
positions: every recompute (opening the House or AddOn_Assembly) re-solves the
assembly and tilts every part, the P-trap by 45 degrees. Suppressing the Fixed
joints (GroundedJoint on Wye001 stays) makes the solver leave the parts as saved.

Run headless (freecadcmd), then graft the old GuiDocument.xml back:
  python3 Drain/graft_guidoc.py OLD.FCStd Drain/DrainAddOn.FCStd OUT.FCStd
"""
import FreeCAD as App
R = "/home/joee/github/alieniron/home-cad/"
rep = open(R + "Drain/suppress_addon_joints_report.txt", "w")
d = App.openDocument(R + "Drain/DrainAddOn.FCStd")
before = {n: d.getObject(n).Placement for n in ("Straight004", "PTrap001", "Straight006")}
for j in d.Objects:
    if j.TypeId == "App::FeaturePython" and getattr(j, "JointType", None) == "Fixed":
        j.Suppressed = True; rep.write("suppressed %s\n" % j.Name)
d.getObject("Assembly").solve()
for n, p in before.items():
    q = d.getObject(n).Placement
    rep.write("%s unchanged=%s\n" % (n, p.isSame(q, 1e-6)))
d.save(); rep.write("SAVED\n"); rep.close()
