# -*- coding: utf-8 -*-
"""Perspective z-buffer render of the bathroom views exported by
render_baths_export.py (run that with freecadcmd first). Plain python3:
    python3 Main/render_baths.py
Writes Main/bath_<view>.png."""
import os
import numpy as np
from PIL import Image

R = os.path.dirname(os.path.abspath(__file__))
W, H = 1400, 1000

CAMS = {   # eye, target, vertical fov (deg)
    "overview": ((8600, 8000, 13500), (5800, 6050, 700), 30),
    "hall_bath": ((5850, 7600, 1750), (5800, 4300, 1250), 52),
    "master_bath": ((5000, 9600, 1750), (4950, 6426, 1250), 50),
}


def render(view):
    d = np.load(os.path.join(R, "_render", view + ".npz"))
    P, C = d["P"], d["C"] * 255.0
    eye, tgt, fov = CAMS[view]
    eye, tgt = np.array(eye, float), np.array(tgt, float)
    fwd = tgt - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    f = (H / 2) / np.tan(np.radians(fov) / 2)
    rel = P - eye
    x = rel @ right; y = rel @ up; z = rel @ fwd
    ok = (z > 50).all(1)
    P, C, x, y, z = P[ok], C[ok], x[ok], y[ok], z[ok]
    sx = W / 2 + f * x / z
    sy = H / 2 - f * y / z
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    light = np.array([-0.35, 0.45, 0.82]); light /= np.linalg.norm(light)
    shade = 0.55 + 0.45 * np.abs(n @ light)
    view_n = np.abs(n @ fwd)
    shade = shade * (0.85 + 0.15 * view_n)
    col = np.clip(C * shade[:, None], 0, 255)

    zb = np.full((H, W), np.inf)
    img = np.full((H, W, 3), 245.0)
    idb = np.full((H, W), -1, int)
    for i in range(len(P)):
        xs, ys, zs = sx[i], sy[i], z[i]
        x0, x1 = int(max(np.floor(xs.min()), 0)), int(min(np.ceil(xs.max()), W - 1))
        y0, y1 = int(max(np.floor(ys.min()), 0)), int(min(np.ceil(ys.max()), H - 1))
        if x0 > x1 or y0 > y1:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, bx, cx), (ay, by, cy) = xs, ys
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not m.any():
            continue
        iz = w0 / zs[0] + w1 / zs[1] + w2 / zs[2]          # perspective-correct 1/z
        dep = 1.0 / np.where(m, iz, 1e-12)
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        upd = m & (dep < sub)
        sub[upd] = dep[upd]
        img[y0:y1 + 1, x0:x1 + 1][upd] = col[i]
        idb[y0:y1 + 1, x0:x1 + 1][upd] = i

    # outline: depth jumps + normal changes
    nz = np.where(idb >= 0, idb, -1)
    nrm = np.zeros((H, W, 3)); nrm[idb >= 0] = n[idb[idb >= 0]]
    zz = np.where(np.isfinite(zb), zb, 1e7)
    edge = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a = zz[:H - dy, :W - dx]; b = zz[dy:, dx:]
        dz = np.abs(a - b) > 0.02 * np.minimum(a, b) + 15
        dn = (np.abs(nrm[:H - dy, :W - dx] - nrm[dy:, dx:]).sum(-1) > 0.3)
        e = dz | dn
        edge[:H - dy, :W - dx] |= e
    img[edge] = img[edge] * 0.35
    Image.fromarray(img.astype(np.uint8)).save(os.path.join(R, "bath_%s.png" % view))
    return len(P)


for v in CAMS:
    print(v, render(v))
