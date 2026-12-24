# -*- coding: utf-8 -*-
"""Theme preview pages (ids 211 229 239 249 259 269 279 289): rebuild from JP with
 - the shipped title chain (theme_titles.py copy in PB/src), but the dark glow closed across word gaps,
   so the divider's centre flourish no longer shows between the words (the JP glyphs are dense enough
   to hide it; the English word space was not)
 - the HOME Menu mock-up labels in English: Internet / (Thu) / Manual / Open
python themes.py [repro]   -> themes/<page>.png
"""
import io, json, os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(W, '..', 'src'))
import theme_titles as TT                      # noqa: E402  (copy; HERE points at PB/src, so pass paths)
PBS = (os.environ['TGAA_ROOT'] + r'\dlc_picturebook')
sys.path.insert(0, PBS)
EN = {json.loads(l)['page']: json.loads(l)['en'] for l in io.open(os.path.join(PBS, 'translations.jsonl'), encoding='utf-8') if l.strip()}
GEORGIA = (os.path.join(r'C:\Windows\Fonts', 'georgiab.ttf'), None)


def draw_title(clean, text, fill, dark, jp_box, fontspec, axis, close_px=0):
    """theme_titles.draw_title, plus close_px: the glow/outline masks are closed horizontally."""
    S = 4
    H = 26
    for px in range(20, 11, -1):
        f = ImageFont.truetype(fontspec[0], px * S)
        w = f.getlength(text)
        if w <= 330 * S:
            break
    Wd = int(w) + 16 * S
    PAD = 12
    cy = (jp_box[1] + jp_box[3]) / 2.0
    x0 = int(round(axis - Wd / (2.0 * S)))
    y0 = int(round(cy - H / 2.0)) - PAD
    HH = H + 2 * PAD
    mask = Image.new('L', (Wd, HH * S), 0)
    d = ImageDraw.Draw(mask)
    asc, desc = f.getmetrics()
    ty = PAD * S + (H * S - (asc + desc)) // 2
    d.text((8 * S, ty), text, font=f, fill=255)
    base = mask
    if close_px:
        k = np.ones((1, close_px * S), np.uint8)
        arr = np.asarray(mask)
        # close only between the x-height rows so the gap fills like a dense Japanese line
        closed = cv2.morphologyEx(arr, cv2.MORPH_CLOSE, k)
        base = Image.fromarray(np.maximum(arr, closed))
    glyph = np.asarray(mask.resize((Wd // S, HH), Image.LANCZOS)).astype(float) / 255
    outline = np.asarray(mask.filter(ImageFilter.MaxFilter(2 * S + 1)).resize((Wd // S, HH), Image.LANCZOS)).astype(float) / 255
    glow = np.asarray(base.filter(ImageFilter.MaxFilter(3 * S + 1)).filter(ImageFilter.GaussianBlur(2 * S)).resize((Wd // S, HH), Image.LANCZOS)).astype(float) / 255
    out = clean.copy().astype(float)
    reg = out[y0:y0 + HH, x0:x0 + Wd // S]
    if close_px:
        cl = np.asarray(base.filter(ImageFilter.MaxFilter(2 * S + 1)).filter(ImageFilter.GaussianBlur(S)).resize((Wd // S, HH), Image.LANCZOS)).astype(float) / 255
        # the closed band only darkens where the open glow did not already: word gaps
        gap = np.clip(cl - outline, 0, 1)
        layers = ((np.clip(glow * 0.9, 0, 0.6), dark * 0.7), (np.clip(gap * 0.85, 0, 0.85), dark * 0.85), (outline, dark), (glyph, fill))
    else:
        layers = ((np.clip(glow * 0.9, 0, 0.6), dark * 0.7), (outline, dark), (glyph, fill))
    for alpha, col in layers:
        reg[:] = reg * (1 - alpha[..., None]) + np.array(col)[None, None, :] * alpha[..., None]
    return np.clip(out, 0, 255).astype(np.uint8), px


def page_title(page, close_px):
    a = np.asarray(Image.open(os.path.join(PBS, 'orig', page + '.png')).convert('RGB')).astype(int)
    clean, axis, err = TT.rebuild_band(a)
    fill, dark, jp_box = TT.title_colours(a, clean)
    title = '\u201c%s\u201d' % EN[page]
    res, px = draw_title(clean, title, fill, dark, jp_box, GEORGIA, axis, close_px)
    return a.astype(np.uint8), res


if __name__ == '__main__':
    os.makedirs(os.path.join(W, 'themes'), exist_ok=True)
    for n in range(1, 9):
        page = 'aoc%02d_theme' % n
        a, res = page_title(page, 0)
        fin = np.asarray(Image.open(os.path.join(PBS, 'final', page + '.png')).convert('RGB'))
        print(page, 'repro diff px', int((res != fin).any(-1).sum()))
