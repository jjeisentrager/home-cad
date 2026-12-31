#!/usr/bin/env python3
"""Graft a GuiDocument.xml back into an FCStd that freecadcmd saved.

DrainAssembly.FCStd is saved headlessly because the GUI save mangles its joint
element references. freecadcmd drops GuiDocument.xml and the view-provider data
files. Without them FreeCAD opens every object hidden. This script copies the
GuiDocument.xml and its data files from the last good file (SRC) into the new
one (DST). Each object that is new in DST gets a view-provider entry cloned from
an existing object of the same type. Its visibility follows the App-side
Visibility that freecadcmd saved. This matters for a Body's tip feature: if
the tip is hidden, a link to that Body draws nothing. Owned-copy Bodies and
CopyOnChangeGroups are always hidden.

usage: graft_guidoc.py SRC.FCStd DST.FCStd OUT.FCStd
"""
import re, sys, zipfile

src, dst, out = sys.argv[1:4]
zs, zd = zipfile.ZipFile(src), zipfile.ZipFile(dst)
g = zs.read("GuiDocument.xml").decode()
types_src = dict((n, t) for t, n in re.findall(r'<Object type="([^"]+)" name="([^"]+)"', zs.read("Document.xml").decode()))
objs_dst = re.findall(r'<Object type="([^"]+)" name="([^"]+)"', zd.read("Document.xml").decode())

vps = {m.group(1): m.group(0) for m in re.finditer(r'        <ViewProvider name="([^"]+)".*?\n        </ViewProvider>\n', g, re.S)}
names_dst = {n for t, n in objs_dst}
# drop entries for objects that no longer exist
for n in [n for n in vps if n not in names_dst]:
    g = g.replace(vps.pop(n), "")

def visible(vp):
    m = re.search(r'<Property name="Visibility" type="App::PropertyBool".*?<Bool value="(\w+)"', vp, re.S)
    return m and m.group(1) == "true"

def analog(t, want_visible):
    cands = [n for n, vp in vps.items() if types_src.get(n) == t]
    pref = [n for n in cands if visible(vps[n]) == want_visible]
    pool = pref or cands
    return pool[-1] if pool else None

doc_d = zd.read("Document.xml").decode()
def doc_visible(n):
    m = re.search(r'<Object name="%s"[^>]*>(.*?)</Object>' % n, doc_d, re.S)
    v = m and re.search(r'name="Visibility".*?<Bool value="(\w+)"', m.group(1), re.S)
    return bool(v) and v.group(1) == "true"

def set_visible(vp, on):
    return re.sub(r'(<Property name="Visibility" type="App::PropertyBool".*?<Bool value=")\w+(")',
                  r'\g<1>%s\g<2>' % ("true" if on else "false"), vp, count=1, flags=re.S)

rank = max([int(x) for x in re.findall(r'treeRank="(\d+)"', g)] or [0])
added = []
for t, n in objs_dst:
    if n in vps:
        continue
    a = analog(t, t == "App::Link")
    if a is None:
        print("no analog for", t, n); continue
    rank += 1
    vp = vps[a]
    vp = vp.replace('<ViewProvider name="%s"' % a, '<ViewProvider name="%s"' % n, 1)
    vp = re.sub(r'treeRank="\d+"', 'treeRank="%d"' % rank, vp, count=1)
    # Visibility follows the saved App-side flag (a Body's tip Pad must show,
    # or a link to that Body draws nothing), except that owned-copy Bodies and
    # their CopyOnChangeGroups stay hidden: shown, they would draw a stray copy
    # at the document origin.
    on = doc_visible(n) and t not in ("PartDesign::Body", "App::LinkGroup", "App::Origin", "App::Line", "App::Plane", "App::Point",
                                     "PartDesign::Line", "PartDesign::Plane", "PartDesign::Point")
    vp = set_visible(vp, on)
    g = g.replace("    </ViewProviderData>", vp + "    </ViewProviderData>", 1)
    vps[n] = vp
    added.append((n, t, a))

g = re.sub(r'<ViewProviderData Count="\d+">', '<ViewProviderData Count="%d">' % len(vps), g, count=1)

with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
    for i in zd.infolist():
        zo.writestr(i, zd.read(i.filename))
    have = set(zd.namelist())
    for i in zs.infolist():
        if i.filename == "GuiDocument.xml":
            zo.writestr("GuiDocument.xml", g)
        elif i.filename not in have:
            zo.writestr(i, zs.read(i.filename))
for a in added:
    print("added VP %-22s %-26s from %s" % a)
print("view providers:", len(vps), "objects:", len(objs_dst))
