# -*- coding: utf-8 -*-
"""GUI step after Drain/bake_addon_drain_frame.py: set AddOn_Assembly's and the
House's Assembly002 (the AddOn kitchen drain) to an identity placement, sync the
AddOn's copies of the drain parts, recompute every open document, and save
AddOn_Assembly and House with the GUI up (so GuiDocument.xml survives and the
House opens already recomputed). The drain files themselves are not saved here.
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD AddOn/fix_addon_drain_link.py
"""
import FreeCAD as App, FreeCADGui as Gui, Part, os, traceback
R = '/home/joee/github/alieniron/home-cad/'
log = open(R + 'AddOn/fix_addon_drain_link_report.txt', 'w', buffering=1)
def w(*a): log.write(' '.join(str(x) for x in a) + '\n')
try:
    d = App.openDocument(R + 'Drain/DrainAddOn.FCStd')
    a = App.openDocument(R + 'AddOn/AddOn_Assembly.FCStd')
    h = App.openDocument(R + 'House/House.FCStd')
    I = App.Placement()
    for doc in (a, h):
        x = doc.getObject('Assembly002'); w(doc.Name, 'Assembly002 was', x.Placement); x.Placement = I
    for o in d.getObject('Assembly').Group:
        c = a.getObject(o.Name)
        if c is not None and getattr(c, 'LinkedObject', None) is not None and c.LinkedObject.Document.Name == 'DrainAddOn':
            c.Placement = o.Placement
    for doc in (a, h):
        doc.recompute()
    for doc in list(App.listDocuments().values()):
        if doc.Name not in ('DrainAddOn', 'DrainAssembly', 'DrainLaundry'):
            doc.recompute()
    Gui.updateGui()
    for doc in (a, h):
        w(doc.Name, 'Assembly002 after recompute', doc.getObject('Assembly002').Placement)
    A = h.getObject('AddOn')
    for n in ('Straight004', 'PTrap001', 'Straight006', 'Wye001'):
        s = Part.getShape(A, 'Assembly002.%s.' % n, needSubElement=True, transform=True); b = s.BoundBox
        w('%-12s X[%.0f,%.0f] Y[%.0f,%.0f] Z[%.0f,%.0f]' % (n, b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
    if os.environ.get('SAVE', '0') == '1':
        a.save(); h.save(); w('SAVED AddOn_Assembly and House')
except Exception:
    w(traceback.format_exc())
log.close(); os._exit(0)
