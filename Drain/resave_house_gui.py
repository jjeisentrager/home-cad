# -*- coding: utf-8 -*-
"""Recompute and GUI-save AddOn_Assembly and House after a drain-file change,
so House.FCStd opens already current. The drain files themselves are saved
headlessly elsewhere (graft_guidoc.py) and are not saved here.
  flatpak run --env=QT_QPA_PLATFORM=offscreen --env=SAVE=1 org.freecad.FreeCAD Drain/resave_house_gui.py
"""
import FreeCAD as App, FreeCADGui as Gui, Part, os, traceback
R = '/home/joee/github/alieniron/home-cad/'
log = open(R + 'Drain/resave_house_gui_report.txt', 'w', buffering=1)
def w(*a): log.write(' '.join(str(x) for x in a) + '\n')
try:
    d = App.openDocument(R + 'Drain/DrainAddOn.FCStd')
    a = App.openDocument(R + 'AddOn/AddOn_Assembly.FCStd')
    h = App.openDocument(R + 'House/House.FCStd')
    for doc in list(App.listDocuments().values()):
        if doc.Name not in ('DrainAddOn', 'DrainAssembly', 'DrainLaundry'):
            doc.recompute()
    Gui.updateGui()
    src = [o.Name for o in d.getObject('Assembly').Group if o.TypeId != 'Assembly::JointGroup']
    for doc in (a, h):
        kids = [c.LinkedObject.Name for c in doc.getObject('Assembly002').Group if getattr(c, 'LinkedObject', None)]
        w(doc.Name, 'Assembly002 children', len(kids), 'missing:', sorted(set(src) - set(kids)), 'stale:', sorted(set(kids) - set(src)))
        for c in doc.getObject('Assembly002').Group:
            if c.ViewObject and not c.ViewObject.Visibility: c.ViewObject.Visibility = True
    A = h.getObject('AddOn')
    for n in src:
        try:
            s = Part.getShape(A, 'Assembly002.%s.' % n, needSubElement=True, transform=True); b = s.BoundBox
            w('%-18s X[%.0f,%.0f] Y[%.0f,%.0f] Z[%.0f,%.0f]' % (n, b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
        except Exception as e: w(n, 'ERR', e)
    if os.environ.get('SAVE', '0') == '1':
        a.save(); h.save(); w('SAVED AddOn_Assembly and House')
except Exception:
    w(traceback.format_exc())
log.close(); os._exit(0)
