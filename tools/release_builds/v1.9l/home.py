# -*- coding: utf-8 -*-
"""HOME Menu mock-up labels on the theme pages, in English.
  pill   インターネット -> Internet      (row-flat blue pill: row-median fill, white text)
  date   1/10(木)      -> 1/10(Thu)     (木 erased with LaMa, "1/10(" moved 6 px left, Thu drawn in the
                                         date's own grey with its white outline)
  bar    説明書 / はじめる -> Manual / Open (row-flat olive bar: row-median fill, white text)
"""
import os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_picturebook'))
FONT = os.path.join(r'C:\Windows\Fonts', 'seguisb.ttf')
FONT_B = os.path.join(r'C:\Windows\Fonts', 'segoeuib.ttf')


def text_alpha(text, px, font=FONT, S=8, track=0.0):
    f = ImageFont.truetype(font, int(round(px * S)))
    w = int(f.getlength(text) + track * S * len(text)) + 4 * S
    asc, desc = f.getmetrics()
    im = Image.new('L', (w, (asc + desc) + 4 * S), 0)
    d = ImageDraw.Draw(im)
    x = 2 * S
    for ch in text:
        d.text((x, 2 * S), ch, font=f, fill=255)
        x += f.getlength(ch) + track * S
    a = np.asarray(im).astype(float) / 255
    ys, xs = np.nonzero(a > 0.02)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape
    H, Wd = int(np.ceil(h / S)), int(np.ceil(w / S))
    pad = np.zeros((H * S, Wd * S)); pad[:h, :w] = a
    return pad.reshape(H, S, Wd, S).mean(axis=(1, 3))


def paste(img, alpha, x, y, col):
    h, w = alpha.shape
    reg = img[y:y + h, x:x + w].astype(float)
    img[y:y + h, x:x + w] = np.clip(reg * (1 - alpha[..., None]) + np.array(col, float) * alpha[..., None] + 0.5, 0, 255).astype(np.uint8)


def flat_rows(img, rect, mask):
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        row = img[y, x0:x1]
        ok = ~mask[y, x0:x1]
        if ok.sum() >= 3 and mask[y, x0:x1].any():
            med = np.median(row[ok].astype(float), axis=0)
            xs = np.nonzero(mask[y, x0:x1])[0] + x0
            img[y, xs] = med.astype(np.uint8)


def pill(img):
    a = img.astype(int)
    blue = (a[..., 2] > 180) & (a[..., 0] < 110)
    ys, xs = np.nonzero(blue[48:68, 86:170]); ys += 48; xs += 86
    px0, px1 = xs.min(), xs.max(); py0, py1 = ys.min(), ys.max()
    inner = (px0 + 3, py0 + 1, px1 - 2, py1)
    m = np.zeros(a.shape[:2], bool)
    reg = a[inner[1]:inner[3], inner[0]:inner[2]]
    rowmed = np.median(reg[..., 0], axis=1)[:, None]
    m[inner[1]:inner[3], inner[0]:inner[2]] = reg[..., 0] > rowmed + 30
    gp = reg[reg[..., 0] > rowmed + 30]
    col = gp[gp[:, 0] >= np.percentile(gp[:, 0], 85)].mean(0)
    gx = np.nonzero(m.any(0))[0]; gy = np.nonzero(m.any(1))[0]
    m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    m[:inner[1]] = False; m[inner[3]:] = False; m[:, :inner[0]] = False; m[:, inner[2]:] = False
    flat_rows(img, inner, m)
    al = text_alpha('Internet', 9.4, FONT_B)
    cx = (gx.min() + gx.max()) / 2.0; cy = (gy.min() + gy.max()) / 2.0
    x = int(round(cx - al.shape[1] / 2.0)); y = int(round(cy - al.shape[0] / 2.0))
    paste(img, al, x, y, col)
    return dict(pill=(int(px0), int(py0), int(px1), int(py1)), glyphs=(int(gx.min()), int(gy.min()), int(gx.max()), int(gy.max())), col=col.round().tolist(), drawn=(x, y, al.shape))


def bar(img):
    a = img.astype(int)
    out = []
    cy_shared = None
    # the olive label bar: find the label glyphs as bright low-saturation pixels in the bar rows
    for (x0, x1), text in (((276, 306), 'Manual'), ((322, 362), 'Open')):
        y0, y1 = 210, 226
        reg = a[y0:y1, x0:x1]
        L = reg.mean(-1); sat = reg.max(-1) - reg.min(-1)
        rowmed = np.median(L, axis=1)[:, None]
        g = (L > rowmed + 45) & (sat < 60)
        if not g.any():
            out.append((text, 'no glyphs')); continue
        gy = np.nonzero(g.any(1))[0]; gx = np.nonzero(g.any(0))[0]
        core = g & (L > rowmed + 90)
        col = reg[core].mean(0) if core.any() else reg[g].mean(0)
        m = np.zeros(a.shape[:2], bool)
        m[y0:y1, x0:x1] = (L > rowmed + 18)
        m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        bx0, by0, bx1, by1 = x0 + gx.min() - 2, y0 + gy.min() - 2, x0 + gx.max() + 3, y0 + gy.max() + 3
        keep = np.zeros_like(m); keep[by0:by1, bx0:bx1] = True
        m &= keep
        flat_rows(img, (bx0 - 6, by0, bx1 + 6, by1), m)
        al = text_alpha(text, 6.6, FONT)
        cx = x0 + (gx.min() + gx.max()) / 2.0; cy = y0 + (gy.min() + gy.max()) / 2.0
        if cy_shared is None:
            cy_shared = y0 + gy.min()
        x = int(round(cx - al.shape[1] / 2.0)); y = int(cy_shared)
        paste(img, al, x, y, col)
        out.append((text, (bx0, by0, bx1, by1), col.round().tolist()))
    return out


def date(img, ref):
    """ref: the JP page 279 (date over a plain purple wallpaper) for the glyph geometry."""
    import lama_inpaint as LI
    a = img.astype(int)
    R = ref.astype(int)

    def core(z, y0=52, y1=65, x0=224, x1=298):
        d = z[y0:y1, x0:x1]; L = d.mean(-1); s = d.max(-1) - d.min(-1)
        return (L < 115) & (s < 45)
    rc = core(R)
    best = None
    for dy in (-1, 0, 1):
        for dx in (-2, -1, 0, 1, 2):
            pc = core(a, 52 + dy, 65 + dy, 224 + dx, 298 + dx)
            sc = (pc & rc).sum() - 0.5 * (pc ^ rc).sum()
            if best is None or sc > best[0]:
                best = (sc, dx, dy)
    _, dx, dy = best
    # reference columns (page 279): "1/10(" 230..251, 木 253..259, ")" 261..262
    y0, y1 = 52 + dy, 65 + dy
    L = a.mean(-1); s = a.max(-1) - a.min(-1)
    cmask = np.zeros(L.shape, bool); cmask[y0:y1, 228 + dx:263 + dx] = ((L < 115) & (s < 45))[y0:y1, 228 + dx:263 + dx]
    # outline = bright pixels within 1 px of the core
    near = cv2.dilate(cmask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    full = near & ((L > 150) | cmask)
    full = cv2.dilate(full.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & cv2.dilate(cmask.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    left = full.copy(); left[:, 253 + dx:] = False          # 1/10(
    kan = full.copy(); kan[:, :253 + dx] = False; kan[:, 260 + dx:] = False   # 木
    rcm = np.zeros(L.shape, bool); rcm[52:65, 228:250] = core(R)[:, 4:26]
    fill_col = R[rcm].mean(0)
    Lr = R.mean(-1); rnear = cv2.dilate(rcm.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~rcm & (Lr > 150)
    oc_ref = R[rnear].mean(0)
    orig = img.copy()
    er = (left | kan).astype(np.uint8)
    img[:] = LI.inpaint(img, er, (220 + dx, y0 - 2, 266 + dx, y1 + 2), scale=4)
    SH = 7
    ys, xs = np.nonzero(left)
    img[ys, xs - SH] = orig[ys, xs]
    # Thu between the moved "(" and the kept ")"
    al = np.pad(text_alpha('Thu', 10, FONT_B, S=1), 1)
    outl = cv2.dilate((al > 0.45).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))).astype(float)
    outl = np.maximum(outl * 0.85, al)
    gx0, gx1 = 252 + dx - SH, 261 + dx
    x = int(round((gx0 + gx1) / 2.0 - al.shape[1] / 2.0))
    ys_ = np.nonzero(cmask.any(1))[0]
    y = int(ys_.min())
    h, w = al.shape
    oc = oc_ref
    paste(img, outl * 0.9, x, y, oc)
    paste(img, al, x, y, fill_col)
    return dict(dx=dx, dy=dy, fill=fill_col.round().tolist(), outline=oc.round().tolist(), thu=(x, y, al.shape))


def do(img, ref):
    img = img.copy()
    info = dict(pill=pill(img), bar=bar(img), date=date(img, ref))
    return img, info
