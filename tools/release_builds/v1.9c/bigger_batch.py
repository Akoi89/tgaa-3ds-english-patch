# -*- coding: utf-8 -*-
"""Bigger Picture Book text, every typeset_medium page (2026-09-24). Writes review/bigger_20260924/batch/
only; final/, boxes_medium.json and the shipped DLC are not touched.

  overlay (see-through) pages: search text boxes that grow the English area right (0..40 px) and up
    (0..12 px) and let it reach the bottom of the visible window, extending Capcom's translucent panel
    over the art where needed (bigger_page.extend). Keep the SMALLEST growth that reaches the biggest
    size; keep the shipped area when nothing gains a size step. Erase = lama2 (cleaner than 'see';
  which left leftovers), except pages listed in SEE_PAGES.
  cream / panel pages: GROW_ALWAYS=1, the typesetter's own grow-over-flat-background search.

    python bigger_batch.py [page,page,...]
Prints one line per page and writes plan.json (the chosen box per page) for the build step.
"""
import io, json, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import typeset as T
import typeset_medium as M
import bigger_page as B

OUT = os.path.join(HERE, 'review', 'bigger_20260924', 'batch')
VIS = M.VIS
SEE_PAGES = {'aoc02_design_07'}     # lama2 pushed the text onto the dark band (2026-09-24 sheet ov_1)
RIGHT = (0, 8, 16, 24, 32, 40)
# how far (rows) a panel may be raised; 12 by default, more on pages still at 9-10 px with it
PAGE_UP = {'aoc03_design_07': 24, 'aoc05_design_05': 24, 'aoc07_design_07': 24, 'aoc08_design_00': 24,
           'aoc08_design_01': 24, 'aoc08_design_03': 24, 'aoc06_design_07': 24,
           'aoc00_design_01': 16}      # 24 reached 12 px but covered the sword hand; 16 gives 11


# pages whose panel is never extended: aoc02_design_07's panel sits in a drawn frame and darkens
# towards it, so any flat extension shows as a lighter patch; it fits 11 px inside
NO_EXTEND = {'aoc02_design_07'}
ERASE_OVERRIDE = {}   # page -> 'see' / 'lama2', filled after the art-damage review


def up_steps(page):
    return tuple(range(0, PAGE_UP.get(page, 12) + 1, 4))
MAXPX = 12
# plain-background pages the grow search could not enlarge; boxes measured by eye on the page
MANUAL_CREAM = {
    'aoc01_design_06': dict(text_box=[237, 177, 422, 247], lhf=1.12),   # below/right of the busts
    'aoc03_design_06': dict(text_box=[28, 10, 286, 72], lhf=1.12),      # above the deerstalker, left of the smoke
}


def fit_px(en, tb):
    area = [tb[0] + 2, tb[1] + 2, tb[2] - 2, tb[3] - 2]
    lhf = next((l for l in (1.22, 1.12, 1.05) if T.render(en, area, M.FONT, T.MIN_PX, l)[0] is not None), None)
    if lhf is None:
        return 0
    for px in range(MAXPX, T.MIN_PX - 1, -1):
        if T.render(en, area, M.FONT, px, lhf)[0] is not None:
            return px
    return 0


def plan_overlay(page, spec, en, a):
    pr = B.panel_rect(a, spec)
    bx0 = min(b[0] for b in spec['boxes']); bx1 = max(b[2] for b in spec['boxes'])
    top = spec.get('area_top', min(b[1] for b in spec['boxes']) + 2) - 2
    bot = min(spec.get('panel_bottom', VIS[3]), VIS[3])
    base = [bx0, top, bx1, bot]
    base_px = fit_px(en, base)
    best = (base_px, 0, base)
    # dark, unwashed art INSIDE the panel (a figure's legs drawn over it) must stay clear of the
    # text; outside the panel the extension washes whatever it covers, so only the inside is tested
    L = a.astype(float).mean(-1)
    inbox = np.zeros(L.shape, bool)
    for b_ in spec['boxes']:
        inbox[b_[1] - 2:b_[3] + 2, b_[0] - 2:b_[2] + 2] = True
    inpanel = np.zeros(L.shape, bool); inpanel[pr[1]:pr[3], pr[0]:pr[2]] = True
    dark = (L < 100) & inpanel & ~inbox

    def clear(tb):
        return dark[tb[1]:tb[3], tb[0]:tb[2]].sum() <= 3
    for r in RIGHT:
        # the panel only rises where the text spans its whole width; raising part of a wider panel
        # draws a light line across whatever figure stands on it (aoc01_design_00, aoc03_design_00)
        span = bx0 <= pr[0] + 12 and bx1 + r >= pr[2] - 12
        for u in up_steps(page):
            # a raise of 1-5 rows reads as a stray light line across the art (aoc01_design_00,
            # aoc03_design_00, aoc06_design_03 in run 1); a raise is 0 rows or at least 6
            rise = pr[1] - (max(VIS[1] + 2, top - u) - 3)
            if 0 < rise < 6:
                continue
            # never raise the panel over art (the raised part washed the judge's
            # hand, the jurors' and Pavlova's boots, Iris's legs): the strip it would cover must be
            # almost all plain paper
            # (withdrawn the same day: it blocked nearly every raise and shrank 24 pages back to 9-10 px;
            # art protection, ART_KEEP_ALL, is what fixed the hands and feet. Kept behind NO_ART_RAISE=1.)
            if os.environ.get('NO_ART_RAISE') == '1' and u > 0 and rise > 0:
                ys0 = max(VIS[1], pr[1] - rise)
                strip = a[ys0:pr[1], max(VIS[0], bx0 - 2):min(VIS[2], bx1 + r + 2)].astype(float)
                art = (np.linalg.norm(strip - M.PAPER, axis=-1) > 30).mean() if strip.size else 0
                if art > 0.03:
                    continue
            # text bottom: the screen edge, or a drawn frame's inner edge when the page has one
            # (erase_bottom, aoc02_design_07: running over it tinted the frame's dark border)
            tb = [bx0, max(VIS[1] + 2, top - u), min(VIS[2], bx1 + r), spec.get('erase_bottom', VIS[3])]
            # a text box poking 1-4 px past the panel's side is pulled back inside: a sliver of
            # extension is all seam, and blending it streaks the art next to it (aoc00_design_01)
            # (a box that runs to the screen edge is left alone: nothing past it can show a seam)
            # and a box ending on or near a panel side keeps the text 6 px inside it ("I pared"
            # sat against the left edge of aoc02_design_07)
            if pr[0] - 4 <= tb[0] < pr[0] + 4 and tb[0] > VIS[0] + 1 and pr[0] > VIS[0] + 1:
                tb[0] = pr[0] + 4
            if pr[2] - 4 < tb[2] <= pr[2] + 4 and tb[2] < VIS[2] - 1 and pr[2] < VIS[2] - 1:
                tb[2] = pr[2] - 4
            if not clear(tb):
                continue
            if page in NO_EXTEND:
                tb = [max(tb[0], pr[0] + 4), max(tb[1], pr[1] + 1), min(tb[2], pr[2] - 4), min(tb[3], pr[3])]
            px = fit_px(en, tb)
            cost = r + 3 * u + (VIS[3] - bot) * 3
            if px > best[0] or (px == best[0] and px > base_px and cost < best[1]):
                best = (px, cost, tb)
    return pr, base, base_px, best


def main():
    boxes = json.load(open(os.path.join(HERE, 'boxes_medium.json')))
    en = {json.loads(l)['page']: json.loads(l)['en'] for l in io.open(os.path.join(HERE, 'translations.jsonl'), encoding='utf-8') if l.strip()}
    only = sys.argv[1].split(',') if len(sys.argv) > 1 else sorted(boxes)
    os.makedirs(OUT, exist_ok=True)
    plan_path = os.path.join(OUT, 'plan.json')
    plan = json.load(open(plan_path)) if os.path.exists(plan_path) else {}
    T.MAX_PX = MAXPX
    for page in only:
        spec = dict(boxes[page])
        a = np.asarray(Image.open(os.path.join(HERE, 'orig', page + '.png')).convert('RGB'))
        if spec['mode'] == 'overlay':
            os.environ['ERASE'] = ERASE_OVERRIDE.get(page, 'see' if page in SEE_PAGES else 'lama2')
            # art running down behind the text (legs, feet, hands) was being repainted by lama2
            # (the judge's hands and feet, the Garridebs' feet, Beate's): protect it on every page
            if os.environ.get('ART_KEEP_ALL', '1') == '1':
                spec['art_keep'] = True
            os.environ.pop('GROW_ALWAYS', None)
            pr, base, base_px, (px, cost, tb) = plan_overlay(page, spec, en[page], a)
            note = ''
            if page in NO_EXTEND:
                tb = [pr[0] + 4, base[1], pr[2] - 4, pr[3]]
                spec['text_box'] = tb
                spec['lhf'] = 1.12          # 10 px at 1.12 vs 9 at 1.22 inside the frame
            elif tb != base:
                spec['text_box'] = tb
                # grow the panel only on the sides the text box actually crosses (a 2-3 px margin on
                # an uncrossed side raised whole panels by 2 rows: aoc01_design_00's line over the legs)
                # the extension always covers the text box (+2 px sides, +3 above); a raise also
                # spans the rest of the panel's width unless a dark figure crosses that part of the
                # strip, in which case it stays over the text only (a step, not a line over the figure)
                L = a.astype(float).mean(-1)
                rt = tb[1] - 3 if tb[1] < pr[1] else pr[1]
                m = np.zeros(L.shape, bool)
                m[max(VIS[1], rt):min(VIS[3], tb[3]), max(VIS[0], tb[0] - 2):min(VIS[2], tb[2] + 2)] = True
                if rt < pr[1]:
                    full = np.zeros(L.shape, bool); full[max(VIS[1], rt):pr[1], pr[0]:pr[2]] = True
                    if (L[full & ~m] < 100).sum() <= 3:
                        m |= full
                m[pr[1]:pr[3], pr[0]:pr[2]] = False
                new = [int(v) for v in (np.where(m.any(0))[0][[0, -1]].tolist() + np.where(m.any(1))[0][[0, -1]].tolist())] if m.any() else pr
                if m.any():
                    alpha, C, n = B.fit_panel(a, pr)
                    out_ = a.astype(float).copy()
                    out_[m] = out_[m] * (1 - alpha) + C * alpha
                    ext = np.clip(out_ + 0.5, 0, 255).astype(np.uint8)
                    # the seam blend runs AFTER the erase (typeset_medium post_erase hook): blending the
                    # raw page smeared Japanese strokes into streaks, and skipping them left the line
                    spec['post_erase'] = (lambda pr_, m_: (lambda cl: B.seam_blend(cl, pr_, m_)[0]))(pr, m.copy())
                    os.makedirs(os.path.join(OUT, 'orig_ext'), exist_ok=True)
                    p = os.path.join(OUT, 'orig_ext', page + '.png')
                    Image.fromarray(ext).save(p)
                    spec['orig_path'] = p
                    note = 'panel %s -> %s a=%s' % (pr, new, np.round(alpha, 2))
                if 'panel_bottom' in spec:
                    spec['panel_bottom'] = max(spec['panel_bottom'], tb[3])
            plan[page] = dict(mode='overlay', erase=os.environ['ERASE'], text_box=spec.get('text_box'), seam_blend='post_erase' in spec,
                              panel=pr, base_px=base_px, planned_px=px, note=note)
        else:
            os.environ['ERASE'] = 'lama2'
            os.environ['GROW_ALWAYS'] = '1'
            plan[page] = dict(mode=spec['mode'], erase='lama2', grow_always=True)
            if page in MANUAL_CREAM:
                spec.update(MANUAL_CREAM[page]); plan[page].update(MANUAL_CREAM[page])
        im, got, area, npx = M.do_page(page, spec, en[page])
        # a see-through page that gains nothing keeps the shipped v1.9b page byte for byte (turning on
        # art_keep for every page re-rendered two of those, aoc02_design_00 / aoc05_design_00)
        if spec['mode'] == 'overlay' and not spec.get('text_box'):
            im = Image.open(os.path.join(HERE, '_bak_final_pre_bigger_20260924', page + '.png')).convert('RGB')
            plan[page]['kept_shipped'] = True
        plan[page].update(px=got, area=area)
        im.save(os.path.join(OUT, page + '.png'))
        ship = Image.open(os.path.join(HERE, 'final', page + '.png')).convert('RGB').crop(VIS)
        c = Image.new('RGB', (ship.width * 2 + 6, ship.height), 'white')
        c.paste(ship, (0, 0)); c.paste(im.crop(VIS), (ship.width + 6, 0))
        c.save(os.path.join(OUT, '_cmp_' + page + '.png'))
        json.dump(plan, open(plan_path, 'w'), indent=1)       # checkpoint after every page
        print('%-16s %-7s %s -> %s px  %s' % (page, spec['mode'], plan[page].get('base_px', '?'), got, plan[page].get('note', '')), flush=True)


if __name__ == '__main__':
    main()
