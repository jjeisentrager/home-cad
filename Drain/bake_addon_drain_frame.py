# -*- coding: utf-8 -*-
"""Bake the AddOn drain's assembly-link rotation into its parts.

The AddOn kitchen drain (Drain/DrainAddOn.FCStd) reaches the House through
AddOn -> Assembly002 (an AssemblyLink with Placement P2 = YPR(0,90,90)), and the
House's own Assembly002 is a rigid link to that link with the same P2. The GUI
draws the parts without P2 (so the drain shows turned 90 deg: the 20 ft run
standing vertical), while shape queries include it. Baking P2 into every part
(part.Placement = P2 * part.Placement) and setting both Assembly002 placements to
identity (done in the GUI step, AddOn/fix_addon_drain_link.py) makes both agree.

Headless (freecadcmd); then graft the old GuiDocument.xml back:
  python3 Drain/graft_guidoc.py OLD.FCStd Drain/DrainAddOn.FCStd OUT.FCStd
"""
import FreeCAD as App
R = "/home/joee/github/alieniron/home-cad/"
rep = open(R + "Drain/bake_addon_drain_frame_report.txt", "w")
a = App.openDocument(R + "AddOn/AddOn_Assembly.FCStd")
P2 = a.getObject("Assembly002").Placement
rep.write("P2 = %s\n" % P2)
if P2.isIdentity():
    rep.write("already baked, nothing to do\n"); rep.close(); raise SystemExit
d = App.openDocument(R + "Drain/DrainAddOn.FCStd")
for o in d.getObject("Assembly").Group:
    if o.TypeId == "App::Link":
        o.Placement = P2.multiply(o.Placement); rep.write("%s -> %s\n" % (o.Name, o.Placement))
d.save(); rep.write("SAVED DrainAddOn\n"); rep.close()
