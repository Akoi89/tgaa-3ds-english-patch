# -*- coding: utf-8 -*-
"""Render the option pages and the comparison sheets.

    python sheets.py

For each page in PAGES (text layer reproduced byte-exact by harness.py; run it first):
  pages/<option>_<page>.png   the full 512x256 page for that option (what would be encoded; the
                              RGB8/RGBA8 texture is lossless and the game shows x 24..424, y 8..248 1:1)
  compare_<page>.png          text region of every option side by side, 3x nearest-neighbour
  overview_te.png             t / e words from every page and option, 4x nearest-neighbour
  problem_te.png              the shipped pages only (option A), t and e words at 4x nearest-neighbour
Options: A shipped font; B t crossbar edit; C Calibri Bold (best alternative in FONTS for the t, see
c_survey.txt); D = B plus the e crossbar edit.
"""
import json
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import harness as H
import glyphs as G

HERE = H.HERE
PAGES = ['aoc01_design_00', 'aoc07_design_00', 'aoc08_design_01']
WIN = r'C:\Windows\Fonts'
OPTIONS = [
    ('A', 'A  shipped (Bahnschrift SemiBold SemiCondensed)', H.VAR_FONT),
    ('B', 'B  same font, t crossbar edited', (os.path.join(HERE, 'fonts', 'B_t.ttf'), b'SemiBold SemiCondensed')),
    ('C', 'C  Calibri Bold', (os.path.join(WIN, 'calibrib.ttf'), None)),
    ('D', 'D  B + e crossbar edited', (os.path.join(HERE, 'fonts', 'D_te.ttf'), b'SemiBold SemiCondensed')),
]
CAPS = (os.environ['TGAA_ROOT'] + r'/dlc_story_audit/azrig/caps')
CAP_CROP = (8, 172, 128, 199)          # screen coords on aoc02_design_00: first two text lines, left part
LABEL_FONT = ImageFont.truetype(os.path.join(WIN, 'segoeui.ttf'), 18)
LABEL_SMALL = ImageFont.truetype(os.path.join(WIN, 'segoeui.ttf'), 14)


def render_option(page, info, ff):
    """Same box and line height as the shipped page; same size when it fits, else the largest
    size that does (typeset's own fit rule), reported."""
    en = H.en_text()[page]
    clean = np.asarray(Image.open(os.path.join(H.WORK, page + '_clean.png')).convert('RGB'))
    for px in range(info['px'], 7, -1):
        alpha, lines = H._orig_render(en, info['box'], ff, px, info['lhf'])
        if alpha is not None:
            out = H.finish(page, H.composite(clean, alpha, info['box']))
            return out, px, lines
    raise RuntimeError('no fit ' + page)


def words(page, ff, px, info, n=4):
    en = H.en_text()[page]
    cb, _ = G.char_boxes(en, info['box'], ff, px, info['lhf'])
    s = ''.join(b[1] for b in cb)
    picks = []
    for w in ('the', 'that', 'art', 'first', 'direct', 'character', 'time', 'it', 'at', 'to', 'but', 'set', 'at'):
        for m in re.finditer(r'(?<![A-Za-z])%s(?![A-Za-z])' % w, s):
            # the whole word must sit on one line
            if cb[m.start()][0] == cb[m.end() - 1][0]:
                picks.append((m.start(), m.end()))
                break
        if len(picks) >= n:
            break
    out = []
    for a, b in picks:
        xs0, xs1 = min(c[2] for c in cb[a:b]), max(c[4] for c in cb[a:b])
        y0, y1 = cb[a][3], cb[a][5]
        out.append((s[a:b], (int(np.floor(xs0)) - 1, int(np.floor(y0)), int(np.ceil(xs1)) + 1, int(np.ceil(y1)))))
    return out


def label(img, text, font=LABEL_FONT, h=28, bg=(255, 255, 255)):
    tw = int(ImageDraw.Draw(Image.new('RGB', (1, 1))).textlength(text, font=font)) + 8
    c = Image.new('RGB', (max(img.width, tw), img.height + h), bg)
    c.paste(img, (0, h))
    ImageDraw.Draw(c).text((4, 3), text, font=font, fill=(0, 0, 0))
    return c


def hcat(ims, gap=12, bg=(255, 255, 255)):
    W = sum(i.width for i in ims) + gap * (len(ims) - 1)
    Hh = max(i.height for i in ims)
    c = Image.new('RGB', (W, Hh), bg)
    x = 0
    for i in ims:
        c.paste(i, (x, 0)); x += i.width + gap
    return c


def vcat(ims, gap=12, bg=(255, 255, 255)):
    W = max(i.width for i in ims)
    Hh = sum(i.height for i in ims) + gap * (len(ims) - 1)
    c = Image.new('RGB', (W, Hh), bg)
    y = 0
    for i in ims:
        c.paste(i, (0, y)); y += i.height + gap
    return c


def main():
    os.makedirs(os.path.join(HERE, 'pages'), exist_ok=True)
    opts = [o for o in OPTIONS if o[2][0].startswith(WIN) or os.path.exists(o[2][0])]
    report = {}
    over_rows, prob_rows = [], []
    for page in PAGES:
        info = json.load(open(os.path.join(H.WORK, page + '.json')))
        final = np.asarray(Image.open(os.path.join(H.PB, 'final', page + '.png')).convert('RGB'))
        x0, y0, x1, y1 = info['box']
        crop = (max(24, x0 - 4), max(8, y0 - 4), min(424, x1 + 4), min(248, y1 + 4))
        cols, wcells = [], []
        for key, name, ff in opts:
            img, px, lines = render_option(page, info, ff)
            Image.fromarray(img).save(os.path.join(HERE, 'pages', '%s_%s.png' % (key, page)))
            same_wrap = lines == info['lines']
            diff = int((img != final).any(-1).sum())
            report['%s %s' % (key, page)] = dict(px=px, same_wrap=same_wrap, lines=len([l for l in lines if l]),
                                                 shipped_lines=len([l for l in info['lines'] if l]), px_changed_vs_final=diff)
            if key == 'A':
                assert diff == 0, 'option A must be the shipped page'
            sub = '%d px, %s' % (px, 'same line breaks' if same_wrap else 'LINE BREAKS CHANGE (%d lines, shipped %d)' % (
                report['%s %s' % (key, page)]['lines'], report['%s %s' % (key, page)]['shipped_lines']))
            reg = Image.fromarray(img).crop(crop)
            reg = reg.resize((reg.width * 3, reg.height * 3), Image.NEAREST)
            cols.append(label(label(reg, sub, LABEL_SMALL, 22), name))
            # word close-ups at 4x
            ws = words(page, ff, px, info)
            cell = hcat([label(Image.fromarray(img).crop(b).resize(((b[2] - b[0]) * 4, (b[3] - b[1]) * 4), Image.NEAREST), w, LABEL_SMALL, 20)
                         for w, b in ws], gap=8)
            wcells.append(label(cell, key, LABEL_SMALL, 20))
            if key == 'A':
                prob_rows.append(label(cell, '%s  (%d px, shipped final/ = what the console shows)' % (page, px), LABEL_FONT))
        sheet = label(hcat(cols, gap=16), '%s  text area, 3x nearest-neighbour (1 block = 1 screen pixel)' % page, LABEL_FONT, 32)
        sheet.save(os.path.join(HERE, 'compare_%s.png' % page))
        over_rows.append(label(hcat(wcells, gap=24), '%s  (%d px shipped)' % (page, info['px']), LABEL_FONT, 30))
    vcat(over_rows, gap=20).save(os.path.join(HERE, 'overview_te.png'))
    # the one Picture Book page with an emulator capture of the CURRENT text: aoc02_design_00 is
    # byte-identical in final/ and the pre-bigger set (match_capture.txt: 1:1 at x 24, y 8, MAE 5.1)
    cap = Image.open(os.path.join(CAPS, 'pb_no2_open.png')).convert('RGB')
    s = 855 / 400.0
    win = cap.crop((311, 0, 311 + 855, int(round(240 * s))))
    native = win.resize((400, 240), Image.BOX)
    fin = Image.open(os.path.join(H.PB, 'final', 'aoc02_design_00.png')).convert('RGB').crop((24, 8, 424, 248))
    r = CAP_CROP
    big = lambda im: im.crop(r).resize(((r[2] - r[0]) * 4, (r[3] - r[1]) * 4), Image.NEAREST)
    raw = win.crop(tuple(int(round(v * s)) for v in r)).resize(((r[2] - r[0]) * 4, (r[3] - r[1]) * 4), Image.LANCZOS)
    caprow = hcat([label(big(fin), 'final/ page (screen crop)', LABEL_SMALL, 20),
                   label(big(native), 'Azahar capture reduced to 400x240', LABEL_SMALL, 20),
                   label(raw, 'Azahar window as captured (upscaled)', LABEL_SMALL, 20)], gap=12)
    prob_rows.append(label(caprow, 'aoc02_design_00 (v1.9b text, unchanged since): shipped page vs a real Azahar capture, 4x', LABEL_FONT))
    vcat(prob_rows, gap=16).save(os.path.join(HERE, 'problem_te.png'))
    json.dump(report, open(os.path.join(HERE, 'sheets_report.json'), 'w'), indent=1)
    for k, v in report.items():
        print('%-20s %s' % (k, v))


if __name__ == '__main__':
    main()
