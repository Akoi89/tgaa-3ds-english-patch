import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
F = 'C:/Windows/Fonts/'
W = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work')
SS = 4
jp = np.array(Image.open((os.environ['TGAA_WORK'] + r'\pics\tex\item0_03_10_1_jp.png')).convert('RGB')).astype(np.float32)
base = np.array(Image.open(os.path.join(W, 'erased.png')).convert('RGB')).astype(np.float32)
H, Wd = base.shape[:2]
L = jp.mean(2)
paper = cv2.medianBlur(L.astype(np.uint8), 31).astype(np.float32)
dd = paper - L


def core(box, thr, frac=0.25):
    x0, y0, x1, y1 = box
    sel = dd[y0:y1, x0:x1] > thr
    px = jp[y0:y1, x0:x1][sel]
    l = px.mean(1)
    k = max(3, int(len(px) * frac))
    return px[np.argsort(l)[:k]].mean(0)


INK = dict(title=core((314, 58, 450, 95), 40), label=core((318, 262, 342, 276), 25),
           blue=core((345, 258, 412, 280), 14, 0.15), clinic=core((324, 287, 415, 310), 40),
           boxink=core((60, 267, 90, 280), 20), digit=core((120, 305, 175, 319), 14, 0.15))


class Canvas:
    def __init__(s):
        s.a = np.zeros((H, Wd), np.float32)

    def text(s, txt, fontfile, size, x, base_y, anchor='l', track=0.0, stroke=0):
        ft = ImageFont.truetype(F + fontfile, int(round(size * SS)))
        adv = [ft.getlength(ch) / SS + track for ch in txt]
        width = sum(adv) - track
        if anchor == 'c':
            x = x - width / 2
        elif anchor == 'r':
            x = x - width
        pad = int(size * 0.8) + 4
        x0 = int(x) - pad
        x1 = int(x + width) + pad + 2
        y0 = int(base_y - size * 1.2) - 2
        y1 = int(base_y + size * 0.5) + 2
        tile = Image.new('L', ((x1 - x0) * SS, (y1 - y0) * SS), 0)
        dr = ImageDraw.Draw(tile)
        cx = (x - x0) * SS
        for ch, a in zip(txt, adv):
            dr.text((cx, (base_y - y0) * SS), ch, font=ft, fill=255, anchor='ls', stroke_width=stroke, stroke_fill=255)
            cx += a * SS
        arr = np.array(tile)
        cov = cv2.resize(arr, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        xa, ya = max(x0, 0), max(y0, 0)
        xb, yb = min(x1, Wd), min(y1, H)
        sub = cov[ya - y0:yb - y0, xa - x0:xb - x0]
        s.a[ya:yb, xa:xb] = np.maximum(s.a[ya:yb, xa:xb], sub)
        return width


def ink_layer(layers):
    out = base.copy()
    cover = np.zeros((H, Wd), np.float32)
    for cv, col, op in layers:
        a = np.clip(cv.a * op, 0, 1)[:, :, None]
        out = out * (1 - a) + np.array(col, np.float32)[None, None, :] * a
        cover = np.maximum(cover, cv.a)
    return out, cover


XD = 116   # new divider column


def divider(img):
    # re-draw the box divider at XD from the JP divider's own pixels (col 96, rows 265-320) and junction patches
    for y in range(265, 321):
        img[y, XD] = jp[y, 96]
    for (ya, yb) in [(283, 286), (302, 305)]:
        img[ya:yb, XD - 2:XD + 3] = jp[ya:yb, 94:99]
    return img


def build(opt):
    if opt == 'A':
        TB, TR, SC, HB = 'timesbd.ttf', 'times.ttf', 'Inkfree.ttf', 'timesbd.ttf'
        tsz, ssz, nsz, csz, bsz = 30, 11, 10.5, 20, 9.5
        hsz, dsz = 12.5, 12
    else:
        TB, TR, SC, HB = 'palab.ttf', 'pala.ttf', 'segoepr.ttf', 'palab.ttf'
        tsz, ssz, nsz, csz, bsz = 29, 11, 10.5, 19, 9.5
        hsz, dsz = 9.5, 10.5
    t = Canvas(); s = Canvas(); n = Canvas(); hw = Canvas(); c = Canvas(); bx = Canvas(); dg = Canvas()
    t.text('Medical', TB, tsz, 384, 63, 'c', stroke=1)
    t.text('Report Card', TB, tsz, 384, 97, 'c', stroke=1)
    s.text('Required for', TR, ssz, 383.5, 147.5, 'c', track=0.7)
    s.text('every visit', TR, ssz, 383.5, 162.5, 'c', track=0.7)
    NX = 298
    wl = n.text('Name:', TR, nsz, NX, 273.5, track=0.5, stroke=1)
    hw.text('Mr John Wilson', SC, hsz, NX + wl + 4, 273.5, stroke=(1 if opt == 'A' else 0))
    c.text('Hotta Clinic', HB, csz, NX + 1, 308, stroke=1)
    LX = 62
    RX = XD + 8
    bx.text('Dentist:', TR, bsz, LX, 277, track=0.4, stroke=1)
    bx.text('Hotta Clinic', TR, bsz, RX, 277, track=0.4, stroke=1)
    bx.text('Date:', TR, bsz, LX, 297, track=0.4, stroke=1)
    bx.text('/', TR, bsz, (XD + 203) / 2, 297, anchor='c', stroke=1)
    bx.text('Record No.', TR, bsz, LX, 316, track=0.4, stroke=1)
    dg.text('372857', SC, dsz, RX + 2, 316)
    return [(t, INK['title'] * 0.95, 1.0), (s, INK['title'] * 1.12, 0.95), (n, INK['label'], 0.95),
            (hw, INK['blue'] * 0.9, 1.0), (c, INK['clinic'] * 0.95, 1.0), (bx, INK['boxink'], 0.92), (dg, INK['digit'], 1.0)]


if __name__ == '__main__':
    for k, v in INK.items():
        print(k, v.round(0))
    for opt in 'AB':
        layers = build(opt)
        out, cover = ink_layer(layers)
        out = divider(out)
        Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)).save(os.path.join(W, 'raw_%s.png' % opt))
        np.save(os.path.join(W, 'cover_%s.npy' % opt), cover)
    print('ok')
