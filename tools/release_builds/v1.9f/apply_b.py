# -*- coding: utf-8 -*-
"""Option B applied (2026-09-27 decision): re-render the 66 commentary pages with fonts/B_t.ttf
through the shipped v1.9c chain, on the exact background the game shows.

    python apply_b.py [page,page,...]     -> applied_pages/<page>.png, applied_work/<page>.json

Per page, exactly as harness.py (ink switched off by wrapping typeset.render), plus the two steps the
3-page harness never needed:
  - labels.py runs after the typesetter on 6 commentary pages (ITEMS); it is run here too, with its
    own code, restricted to the page (LABEL_BASES / LABEL_OUT pointed into applied_work/).
  - aoc02_design_00 / aoc05_design_00 are kept v1.9b pages in v1.9c (bigger_batch kept_shipped): their
    chain is typeset_medium.do_page on boxes_medium.json with ERASE=lama2, MAX_PX 12, no art_keep.
Asserts: shipped font through the chain == final/ (0 px); B's line breaks and every character position
identical; changed px vs final/ counted inside the t cells (strict, and with the 3 px LANCZOS reach
used by chk_b.py). Nothing outside t_fix_20260927/ is written. Checkpoints per page (resume = rerun).
"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image

import harness as H
import glyphs as G

T = H.T
PB = H.PB
HERE = H.HERE
OUTP = os.path.join(HERE, 'applied_pages')
AW = os.path.join(HERE, 'applied_work')
B_FONT = (os.path.join(HERE, 'fonts', 'B_t.ttf'), b'SemiBold SemiCondensed')
KEPT = {'aoc02_design_00', 'aoc05_design_00'}
PLAIN = H.PLAIN


def commentary():
    rows = json.load(open(os.path.join(HERE, 'inventory.json')))
    pages = [r[0] for r in rows if r[1].startswith('typeset')]
    assert len(pages) == 66, len(pages)
    return pages


def label_items(page):
    import labels as L
    return [it for it in L.ITEMS if it[0] == page]


def run_labels(page, img, tag):
    """labels.py main() on this page only, input = img, returns the labelled page."""
    import labels as L
    items = label_items(page)
    if not items:
        return img
    src = os.path.join(AW, 'lb_in_' + tag)
    dst = os.path.join(AW, 'lb_out_' + tag)
    os.makedirs(src, exist_ok=True); os.makedirs(dst, exist_ok=True)
    Image.fromarray(img).save(os.path.join(src, page + '.png'))
    keep_items = L.ITEMS
    old = {k: os.environ.get(k) for k in ('LABEL_BASES', 'LABEL_OUT', 'LABEL_ERASE')}
    os.environ['LABEL_BASES'] = os.path.relpath(src, PB)
    os.environ['LABEL_OUT'] = os.path.relpath(dst, PB)
    os.environ.pop('LABEL_ERASE', None)
    L.ITEMS = items
    try:
        L.main()
    finally:
        L.ITEMS = keep_items
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return np.asarray(Image.open(os.path.join(dst, page + '.png')).convert('RGB')).copy()


def chain(page, clean, call, ff, tag):
    en = H.en_text()[page]
    alpha, lines = H._orig_render(en, call['box'], ff, call['px'], call['lhf'])
    assert alpha is not None, (page, 'no fit', ff)
    out = H.finish(page, H.composite(clean, alpha, call['box']))
    out = run_labels(page, out, tag)
    return out, lines


BB_RAN = [None]


def kept_by_bb(page):
    """bigger_batch keeps a see-through page that gains nothing as the v1.9b page, byte for byte
    (its kept_shipped flag). The shipped plan.json does not always record the flag (aoc04_design_00),
    so ask bigger_batch itself: run it for the page (ink off, into work/bb) and read its plan."""
    import bigger_batch as BB
    import typeset_medium as M
    boxes = json.load(open(os.path.join(PB, 'boxes_medium.json')))
    if page not in boxes or boxes[page]['mode'] != 'overlay':
        return False
    BB.OUT = os.path.join(H.WORK, 'bb')
    os.makedirs(BB.OUT, exist_ok=True)
    argv = sys.argv
    sys.argv = ['bigger_batch', page]
    try:
        BB.main()
    finally:
        sys.argv = argv
    plan = json.load(open(os.path.join(BB.OUT, 'plan.json')))
    BB_RAN[0] = page
    return bool(plan[page].get('kept_shipped'))


def clean_and_calls(page):
    en = H.en_text()[page]
    H.CALLS.clear()
    BB_RAN[0] = None
    T.render = H._spy
    try:
        if page in PLAIN:
            os.environ['BIGGER'] = '1'
            blocks = json.load(open(os.path.join(PB, 'blocks.json')))[page]
            im, px, area, nl = T.do_page(page, blocks, en, H.VAR_FONT)
            clean = np.asarray(im.convert('RGB')).copy()
            cands = [c for c in H.CALLS if c['px'] == px and c['box'] == list(area)]
            kind = 'plain'
        elif page in KEPT or kept_by_bb(page):
            H.CALLS.clear()
            import typeset_medium as M
            boxes = json.load(open(os.path.join(PB, 'boxes_medium.json')))
            os.environ['ERASE'] = 'lama2'
            os.environ.pop('GROW_ALWAYS', None)
            T.MAX_PX = 12
            im, got, area, npx = M.do_page(page, dict(boxes[page]), en)
            clean = np.asarray(im.convert('RGB')).copy()
            cands = [H.CALLS[-1]]
            kind = 'kept_v19b'
        else:
            import bigger_batch as BB
            BB.OUT = os.path.join(H.WORK, 'bb')
            os.makedirs(BB.OUT, exist_ok=True)
            if BB_RAN[0] != page:          # kept_by_bb already ran it for overlay pages
                argv = sys.argv
                sys.argv = ['bigger_batch', page]
                try:
                    BB.main()
                finally:
                    sys.argv = argv
            clean = np.asarray(Image.open(os.path.join(BB.OUT, page + '.png')).convert('RGB')).copy()
            cands = [H.CALLS[-1]]
            kind = 'medium'
    finally:
        T.render = H._orig_render
    uniq = []
    for c in cands:
        if c not in uniq:
            uniq.append(c)
    return clean, uniq, kind


def cells(page, ff, call, letter='t'):
    cb, lines = G.char_boxes(H.en_text()[page], call['box'], ff, call['px'], call['lhf'])
    strict = np.zeros((256, 512), bool)
    reach = np.zeros((256, 512), bool)
    n = 0
    for b in cb:
        if b[1] == letter:
            n += 1
            y0, y1 = int(np.floor(b[3])), int(np.ceil(b[5]))
            strict[y0:y1, int(np.floor(b[2])):int(np.ceil(b[4]))] = True
            # the 4x -> 1x LANCZOS downsample reaches 3 output px in x AND y (a tight 1.12 line
            # height puts a t's ringing one row into the line above, 1 grey level)
            reach[max(0, y0 - 3):y1 + 3, int(b[2]) - 3:int(np.ceil(b[4])) + 3] = True
    return cb, strict, reach, n


def do(page):
    os.makedirs(OUTP, exist_ok=True); os.makedirs(AW, exist_ok=True)
    jp = os.path.join(AW, page + '.json')
    if os.path.exists(jp) and os.path.exists(os.path.join(OUTP, page + '.png')):
        print('%-16s done (checkpoint)' % page, flush=True)
        return json.load(open(jp))
    final = np.asarray(Image.open(os.path.join(PB, 'final', page + '.png')).convert('RGB'))
    clean, cands, kind = clean_and_calls(page)
    best = None
    for c in cands:
        a_img, a_lines = chain(page, clean, c, H.VAR_FONT, 'A')
        d = int((a_img != final).any(-1).sum())
        if best is None or d < best[0]:
            best = (d, c, a_lines)
        if d == 0:
            break
    repro, call, a_lines = best
    assert repro == 0, '%s: shipped font through the chain differs from final/ in %d px' % (page, repro)
    b_img, b_lines = chain(page, clean, call, B_FONT, 'B')
    cb_a, _, _, _ = cells(page, H.VAR_FONT, call)
    cb_b, strict, reach, nt = cells(page, B_FONT, call)
    same_lines = b_lines == a_lines
    same_pos = cb_a == cb_b
    d = (b_img != final).any(-1)
    # labels.py's LaMa erase sees the whole page as context, so re-inked t's can nudge its fill by a
    # grey level far from any t (aoc04_design_04 "Buttons": 4 px, +-1). The decision is "no pixel
    # outside t glyphs changes", so those pixels keep the shipped value, only when they lie inside a
    # label's erase box (+8 px for the mask dilation) and differ by <= 2. Counted and reported.
    lama_noise = 0
    if label_items(page):
        noise = d & ~reach
        if noise.any():
            lb = np.zeros(d.shape, bool)
            for it in label_items(page):
                x0, y0, x1, y1 = it[1]
                lb[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8] = True
            delta = np.abs(b_img.astype(int) - final.astype(int)).max(-1)
            assert not (noise & ~lb).any() and delta[noise].max() <= 2, (page, 'label noise out of bounds', int(noise.sum()), int(delta[noise].max()))
            b_img = b_img.copy()
            b_img[noise] = final[noise]
            lama_noise = int(noise.sum())
            d = (b_img != final).any(-1)
    ys, xs = np.nonzero(d)
    info = dict(page=page, kind=kind, px=call['px'], lhf=call['lhf'], box=call['box'], repro_diff_px=repro,
                same_line_breaks=same_lines, same_char_positions=same_pos, n_t=nt,
                changed_px=int(d.sum()), outside_t_cell_strict=int((d & ~strict).sum()),
                outside_t_cell_reach3=int((d & ~reach).sum()),
                max_delta_outside_strict=int(np.abs(b_img.astype(int) - final.astype(int)).max(-1)[d & ~strict].max()) if (d & ~strict).any() else 0,
                max_delta_inside=int(np.abs(b_img.astype(int) - final.astype(int)).max()),
                changed_bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None,
                labels=bool(label_items(page)), label_lama_noise_kept_shipped=lama_noise)
    assert same_lines and same_pos, info
    assert info['outside_t_cell_reach3'] == 0, info
    Image.fromarray(b_img).save(os.path.join(OUTP, page + '.png'))
    json.dump(info, open(jp, 'w'), indent=1)
    print('%-16s %-9s %2d px  t %3d  changed %5d  outside t cell: strict %4d (max delta %2d), +3px reach %d  lines same %s  pos same %s%s' % (
        page, kind, call['px'], nt, info['changed_px'], info['outside_t_cell_strict'], info['max_delta_outside_strict'], info['outside_t_cell_reach3'],
        same_lines, same_pos, ('  +labels (LaMa noise kept shipped: %d px)' % lama_noise) if info['labels'] else ''), flush=True)
    return info


if __name__ == '__main__':
    pages = sys.argv[1].split(',') if len(sys.argv) > 1 else commentary()
    for p in pages:
        do(p)
