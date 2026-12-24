# -*- coding: utf-8 -*-
"""Re-run the SHIPPED Picture Book pipeline for a page with the ink switched off, so the page's
text layer can be re-rendered in any font on exactly the background the game shows.

    python harness.py page[,page...]      -> work/<page>_clean.png + work/<page>.json

How: typeset.render is wrapped. Every call runs the real renderer (so every fit decision is the
shipped one), is recorded, and hands back an all-zero alpha, so the composite leaves the erased
background untouched. The last recorded fitting call of a see-through/cream page (typeset_medium)
is its composite call; for plain pages (typeset.py) the chosen call is found by re-rendering each
candidate and keeping the one that reproduces final/ (see reproduce()).

Pipelines, exactly as they made final/ (2026-09-24, plan.json 16:55, ts_big_log.txt):
  typeset_medium pages: bigger_batch.main() with OUT redirected into work/ (LaMa, panel extension,
                        seam blend, art_keep all as shipped)
  plain pages:          BIGGER=1 typeset.do_page() then restore_art.restore()
Nothing outside t_fix_20260927/ is written.
"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PB = os.path.dirname(HERE)
WORK = os.path.join(HERE, 'work')
sys.path.insert(0, PB)
import typeset as T            # noqa: E402

VAR_FONT = (os.path.join(r'C:\Windows\Fonts', 'bahnschrift.ttf'), b'SemiBold SemiCondensed')
PLAIN = set(T.HIGH)
_orig_render = T.render
CALLS = []


def _spy(text, box, fontfile, px, lhf=1.22):
    alpha, lines = _orig_render(text, box, fontfile, px, lhf)
    if alpha is None:
        return alpha, lines
    CALLS.append(dict(box=list(box), px=px, lhf=lhf))
    return np.zeros_like(alpha), lines


def en_text():
    return {json.loads(l)['page']: json.loads(l)['en'] for l in io.open(os.path.join(PB, 'translations.jsonl'), encoding='utf-8') if l.strip()}


def composite(clean, alpha, box, ink=T.INK):
    out = clean.copy()
    x0, y0, x1, y1 = box
    reg = out[y0:y1, x0:x1].astype(float)
    out[y0:y1, x0:x1] = np.clip(reg * (1 - alpha[..., None]) + np.array(ink, float) * alpha[..., None], 0, 255).astype(np.uint8)
    return out


def restore_plain(page, img):
    """restore_art.restore() reads its page from a folder under dlc_picturebook; hand it one in work/."""
    import restore_art
    d = os.path.join(WORK, '_restore_src')
    os.makedirs(d, exist_ok=True)
    Image.fromarray(img).save(os.path.join(d, page + '.png'))
    out, _ = restore_art.restore(page, os.path.relpath(d, PB))
    return out.astype(np.uint8)


def finish(page, img):
    return restore_plain(page, img) if page in PLAIN else img


def reproduce(page):
    os.makedirs(WORK, exist_ok=True)
    en = en_text()[page]
    CALLS.clear()
    T.render = _spy
    try:
        if page in PLAIN:
            os.environ['BIGGER'] = '1'
            blocks = json.load(open(os.path.join(PB, 'blocks.json')))[page]
            im, px, area, nl = T.do_page(page, blocks, en, VAR_FONT)
            clean = np.asarray(im.convert('RGB')).copy()
            cands = [c for c in CALLS if c['px'] == px and c['box'] == list(area)]
        else:
            import typeset_medium as M
            M.T.render = _spy
            import bigger_batch as BB
            BB.OUT = os.path.join(WORK, 'bb')
            os.makedirs(BB.OUT, exist_ok=True)
            argv = sys.argv
            sys.argv = ['bigger_batch', page]
            try:
                BB.main()
            finally:
                sys.argv = argv
            clean = np.asarray(Image.open(os.path.join(BB.OUT, page + '.png')).convert('RGB')).copy()
            cands = [CALLS[-1]]
    finally:
        T.render = _orig_render
    final = np.asarray(Image.open(os.path.join(PB, 'final', page + '.png')).convert('RGB'))
    best = None
    seen = []
    for c in cands:
        key = (tuple(c['box']), c['px'], c['lhf'])
        if key in seen:
            continue
        seen.append(key)
        alpha, lines = _orig_render(en, c['box'], VAR_FONT, c['px'], c['lhf'])
        out = finish(page, composite(clean, alpha, c['box']))
        diff = int((out != final).any(-1).sum())
        if best is None or diff < best[0]:
            best = (diff, c, lines)
    diff, c, lines = best
    Image.fromarray(clean).save(os.path.join(WORK, page + '_clean.png'))
    info = dict(page=page, kind='plain' if page in PLAIN else 'medium', box=c['box'], px=c['px'], lhf=c['lhf'],
                lines=lines, repro_diff_px=diff)
    json.dump(info, open(os.path.join(WORK, page + '.json'), 'w'), indent=1)
    print('%-16s %-6s px %d lhf %.2f box %s  reproduction vs final/: %d differing px' % (
        page, info['kind'], c['px'], c['lhf'], c['box'], diff), flush=True)
    return info


if __name__ == '__main__':
    for p in sys.argv[1].split(','):
        reproduce(p)
