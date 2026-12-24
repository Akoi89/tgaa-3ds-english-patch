# -*- coding: utf-8 -*-
"""Handwritten labels/tags/notes, PB fix 2026-10-09 (successor of dlc_picturebook/labels.py).

apply(img, jp, items) -> img with each item's Japanese erased (LaMa on an ink-only mask measured on the
JP page) and the English drawn in a hand matched to the original's weight and colour.

item keys
  box     (x0,y0,x1,y1) where the Japanese ink is (erase region)
  mode    'dark' (pencil/pen/marker darker than its surroundings), 'red' (red/pink/orange ink: R-max(G,B)),
          'light' (pale ink on a darker swash), 'lumNNN' (darker than luminance NNN: pen over highlighter)
  thr     darkness threshold for 'dark' (default 30)
  keep    list of (x0,y0,x1,y1) inside box never erased (dates, signatures)
  lines   English lines;  xy (x,y) top-left;  px size;  font key;  w stroke width in 1/4 px (weight)
  col     ink colour (default: sampled from the erased ink, darkest 35%)
  lh      line height factor;  rot  degrees (anticlockwise);  dil  mask dilation (default 3)
  noerase True: draw only
"""
import os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_picturebook'))
FD = r'C:\Windows\Fonts'
FONTS = {'print': 'segoepr.ttf', 'printb': 'segoeprb.ttf', 'script': 'segoesc.ttf', 'scriptb': 'segoescb.ttf',
         'ink': 'Inkfree.ttf', 'mv': 'mvboli.ttf', 'georgiab': 'georgiab.ttf', 'georgia': 'georgia.ttf',
         'comic': 'comic.ttf', 'comicb': 'comicbd.ttf'}


def ink_mask(a, box, mode, thr=30, satmax=60, deep=80):
    x0, y0, x1, y1 = box
    A = a.astype(int)
    lum = A.mean(-1)
    m = np.zeros(lum.shape, bool)
    if mode == 'dark':
        med = cv2.medianBlur(np.clip(lum, 0, 255).astype(np.uint8), 9).astype(float)
        m[y0:y1, x0:x1] = (med - lum)[y0:y1, x0:x1] > thr
    elif mode == 'red':
        r = A[..., 0] - np.maximum(A[..., 1], A[..., 2])
        m[y0:y1, x0:x1] = r[y0:y1, x0:x1] > thr
    elif mode == 'light':
        med = cv2.medianBlur(np.clip(lum, 0, 255).astype(np.uint8), 9).astype(float)
        m[y0:y1, x0:x1] = (lum - med)[y0:y1, x0:x1] > thr
    elif mode == 'black':
        sat = A.max(-1) - A.min(-1)
        m[y0:y1, x0:x1] = (((lum < thr) & (sat < satmax)) | (lum < deep))[y0:y1, x0:x1]
    elif mode.startswith('lum'):
        m[y0:y1, x0:x1] = lum[y0:y1, x0:x1] < int(mode[3:])
    return m


def sample_col(a, m, light=False):
    px = a[m].astype(float)
    if not len(px):
        return np.array([60, 55, 50.])
    L = px.mean(-1)
    if light:
        return px[L >= np.percentile(L, 88)].mean(0)
    return px[L <= np.percentile(L, 12)].mean(0)


def render(lines, px, font, w=0, lh=1.15, S=4, rot=0, track=0.0):
    f = ImageFont.truetype(os.path.join(FD, FONTS.get(font, font)), int(round(px * S)))
    asc, desc = f.getmetrics()
    lw = [f.getlength(l) + track * S * len(l) for l in lines]
    Wd = int(max(lw)) + 8 * S + 2 * w
    H = int(round(px * lh * S)) * (len(lines) - 1) + asc + desc + 8 * S + 2 * w
    im = Image.new('L', (Wd, H), 0)
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = 4 * S + w
        for ch in l:
            d.text((x, 4 * S + w + i * int(round(px * lh * S))), ch, font=f, fill=255, stroke_width=w, stroke_fill=255)
            x += f.getlength(ch) + track * S
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    arr = np.asarray(im)
    ys, xs = np.nonzero(arr > 8)
    # keep the 4 px margin geometry: top-left of the canvas maps to xy - 4 px... crop to ink, report offset
    y0, x0 = ys.min(), xs.min()
    y0 -= y0 % S; x0 -= x0 % S
    arr = arr[y0:, x0:]
    h, wd = arr.shape
    H2, W2 = -(-h // S) * S, -(-wd // S) * S
    pad = np.zeros((H2, W2)); pad[:h, :wd] = arr
    small = pad.reshape(H2 // S, S, W2 // S, S).mean(axis=(1, 3)) / 255.0
    return small, (x0 // S - 4, y0 // S - 4)


def apply(img, jp, items, log=None):
    img = img.copy()
    import lama_inpaint as LI
    for it in items:
        box = it['box']
        if not it.get('noerase'):
            m = ink_mask(jp, box, it.get('mode', 'dark'), it.get('thr', 30), it.get('satmax', 60), it.get('deep', 80))
            for k in it.get('keep', []):
                m[k[1]:k[3], k[0]:k[2]] = False
            col = np.array(it['col'], float) if it.get('col') is not None else sample_col(jp, m, it.get('mode') == 'light')
            d = it.get('dil', 3)
            mm = cv2.dilate(m.astype(np.uint8), np.ones((d, d), np.uint8)) if d > 1 else m.astype(np.uint8)
            for k in it.get('keep', []):
                mm[k[1]:k[3], k[0]:k[2]] = 0
            img = LI.inpaint(img, mm, box, scale=2)
        else:
            col = np.array(it['col'], float)
        if it.get('lines'):
            al, (ox, oy) = render(it['lines'], it['px'], it.get('font', 'print'), it.get('w', 0), it.get('lh', 1.15), rot=it.get('rot', 0), track=it.get('track', 0.0), S=it.get('S', 4))
            x, y = it['xy'][0] + ox, it['xy'][1] + oy
            h, w = al.shape
            H, W = img.shape[:2]
            hh, ww = min(h, H - y), min(w, W - x)
            reg = img[y:y + hh, x:x + ww].astype(float)
            a = np.clip(al[:hh, :ww, None], 0, 1) ** it.get('gamma', 1.0) * it.get('opacity', 1.0)
            img[y:y + hh, x:x + ww] = np.clip(reg * (1 - a) + col * a + 0.5, 0, 255).astype(np.uint8)
            if log is not None:
                log.append('%s -> %s at %s %dpx %s col %s' % (box, ' / '.join(it['lines']), (x, y, x + w, y + h), it['px'], it.get('font', 'print'), col.round().tolist()))
    return img
