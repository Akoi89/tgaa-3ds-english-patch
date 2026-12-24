# -*- coding: utf-8 -*-
"""PB harness: the shipped Picture Book chain, read-only on dlc_picturebook, writing only under PB/work.

clean(page)   -> RGB uint8 background the shipped page was typeset on (ink off)
call(page)    -> dict(box, px, lhf) of the shipped (option B) text render
ink(page)     -> alpha (box-sized float) of the shipped text, B font
compose(page, clean) -> page with the shipped text (and restore_art for plain pages), no labels
"""
import io, json, os, sys
import numpy as np
from PIL import Image
PB_SRC = (os.environ['TGAA_ROOT'] + r'\dlc_picturebook')
TFIX = os.path.join(PB_SRC, 't_fix_20260927')
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PB_SRC)
import typeset as T          # noqa: E402
B_FONT = (os.path.join(TFIX, 'fonts', 'B_t.ttf'), b'SemiBold SemiCondensed')
VIS = (24, 8, 424, 248)
PLAIN = set(T.HIGH)
_orig_render = T.render
EN = {json.loads(l)['page']: json.loads(l)['en'] for l in io.open(os.path.join(PB_SRC, 'translations.jsonl'), encoding='utf-8') if l.strip()}


def call(page):
    j = json.load(open(os.path.join(TFIX, 'applied_work', page + '.json')))
    return dict(box=j['box'], px=j['px'], lhf=j['lhf'], kind=j['kind'], labels=j.get('labels'))


def rgb(p):
    return np.asarray(Image.open(p).convert('RGB')).copy()


def orig(page):
    return rgb(os.path.join(PB_SRC, 'orig', page + '.png'))


def final(page):
    return rgb(os.path.join(PB_SRC, 'final', page + '.png'))


def clean(page):
    c = call(page)
    if page not in PLAIN:
        p = os.path.join(TFIX, 'work', 'bb', page + '.png')
        if os.path.exists(p) and c['kind'] != 'kept_v19b':
            return rgb(p)
        cache = os.path.join(W, 'clean', page + '.png')
        if os.path.exists(cache):
            return rgb(cache)
        # kept v1.9b pages (aoc02_design_00 / aoc05_design_00): typeset_medium on boxes_medium, ink off
        import typeset_medium as M
        boxes = json.load(open(os.path.join(PB_SRC, 'boxes_medium.json')))
        os.environ['ERASE'] = 'lama2'; os.environ.pop('GROW_ALWAYS', None)
        T.MAX_PX = 12
        T.render = lambda *a, **k: (lambda r: (None if r[0] is None else np.zeros_like(r[0]), r[1]))(_orig_render(*a, **k))
        M.T.render = T.render
        try:
            im, got, area, npx = M.do_page(page, dict(boxes[page]), EN[page])
        finally:
            T.render = _orig_render; M.T.render = _orig_render
        a = np.asarray(im.convert('RGB')).copy()
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        Image.fromarray(a).save(cache)
        return a
    cache = os.path.join(W, 'clean', page + '.png')
    if os.path.exists(cache):
        return rgb(cache)
    os.environ['BIGGER'] = '1'
    T.render = lambda *a, **k: (lambda r: (None if r[0] is None else np.zeros_like(r[0]), r[1]))(_orig_render(*a, **k))
    try:
        blocks = json.load(open(os.path.join(PB_SRC, 'blocks.json')))[page]
        im, px, area, nl = T.do_page(page, blocks, EN[page], B_FONT)
    finally:
        T.render = _orig_render
    a = np.asarray(im.convert('RGB')).copy()
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    Image.fromarray(a).save(cache)
    return a


def ink(page, font=B_FONT, c=None, text=None):
    c = c or call(page)
    al, lines = _orig_render(text or EN[page], c['box'], font, c['px'], c['lhf'])
    return al, lines


def composite(cl, alpha, box, inkc=T.INK):
    out = cl.copy()
    x0, y0, x1, y1 = box
    reg = out[y0:y1, x0:x1].astype(float)
    out[y0:y1, x0:x1] = np.clip(reg * (1 - alpha[..., None]) + np.array(inkc, float) * alpha[..., None], 0, 255).astype(np.uint8)
    return out


def restore_plain(page, img):
    import restore_art
    d = os.path.join(W, '_restore_src')
    os.makedirs(d, exist_ok=True)
    Image.fromarray(img).save(os.path.join(d, page + '.png'))
    out, _ = restore_art.restore(page, os.path.relpath(d, PB_SRC))
    return out.astype(np.uint8)


def compose(page, cl, c=None, text=None):
    c = c or call(page)
    al, lines = ink(page, c=c, text=text)
    out = composite(cl, al, c['box'])
    if page in PLAIN:
        out = restore_plain(page, out)
    return out


if __name__ == '__main__':
    pages = sys.argv[1].split(',')
    for p in pages:
        try:
            c = call(p)
        except FileNotFoundError:
            print(p, 'no call'); continue
        out = compose(p, clean(p), c)
        f = final(p)
        d = (out != f).any(-1)
        print('%-16s %-6s labels=%s repro diff px %d' % (p, c['kind'], c['labels'], d.sum()))
