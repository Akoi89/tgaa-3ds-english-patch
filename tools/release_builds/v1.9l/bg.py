# -*- coding: utf-8 -*-
"""See-through page backgrounds, rebuilt from Capcom's JP page (PB fix, 2026-10-09).

modes
  ship : the shipped chain (orig_ext + seam blend) - sanity, must reproduce the shipped clean page
  E    : panel extension with the page's MEASURED panel (top/sides found on the JP page, C = the
         page's own paper inside the panel, alpha fitted with C fixed), Capcom's 1 px half-coverage
         edge on the new outer edges, seam blend on the old edge as shipped
  H    : no extension; Capcom's panel stays exactly as drawn, and outside it the English letters get
         a soft panel-coloured halo (full panel strength within R0 px of a letter, fading to 0 at R1),
         so art the text does not touch (feet, hands, legs, the backpack) stays exactly as in the JP page
Erase = the shipped lama2 chain (typeset_medium.do_page, art_keep) on the new background.
"""
import json, os, sys
import cv2
import numpy as np
from PIL import Image
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(W, '..', 'src'))      # copies of the pipeline scripts (bigger_page etc.)
import pbh                                             # noqa: E402  (puts dlc_picturebook on sys.path after src)
import typeset as T                                    # noqa: E402
import typeset_medium as M                             # noqa: E402
import bigger_page as B                                # noqa: E402
VIS = pbh.VIS
PLAN = json.load(open(os.path.join(pbh.TFIX, 'work', 'bb', 'plan.json')))
BOXES = json.load(open(os.path.join(pbh.PB_SRC, 'boxes_medium.json')))


def lum(a):
    return a.astype(float).mean(-1)


def real_top(O, x0, x1, y_from, y_to, C):
    """Capcom's panel top: the row e with the most columns that are dark and stable for 5 rows above e,
    stable for 4 rows from e+1, brighter below by a panel-like ratio, and still art below (not paper)."""
    L = lum(O); Cl = float(np.mean(C))
    best = (0, None, None)
    for e in range(y_from, y_to):
        good = []
        for x in range(x0 + 2, x1 - 2):
            up = L[e - 6:e - 1, x]; dn = L[e + 1:e + 5, x]
            if up.max() >= 170 or up.std() > 6 or dn.std() > 6 or dn.mean() > Cl - 12:
                continue
            r = (dn.mean() - up.mean()) / (Cl - up.mean())
            if 0.4 < r < 0.95:
                good.append(r)
        if len(good) > best[0]:
            best = (len(good), e, float(np.median(good)))
    return best[1], (None if best[2] is None else round(best[2], 2)), best[0]


def paper_in(O, r):
    x0, y0, x1, y1 = r
    reg = O[y0 + 2:y1 - 1, x0 + 2:x1 - 2].reshape(-1, 3).astype(int)
    lum_ = reg.mean(-1)
    return np.median(reg[lum_ >= np.percentile(lum_, 90)], axis=0)


def fit_alpha(O, top, x0, x1, C):
    A = O.astype(float)
    L = lum(O)
    vals = []
    for x in range(x0 + 2, x1 - 2):
        if L[top - 4, x] < 170 and abs(L[top - 4, x] - L[top - 6, x]) < 8 and abs(L[top + 3, x] - L[top + 5, x]) < 8:
            out = A[top - 4, x]; ins = A[top + 3, x]
            if (C - out).min() > 40:
                vals.append((ins - out) / (C - out))
    if len(vals) < 5:
        return None, len(vals)
    return np.clip(np.median(np.array(vals), axis=0), 0.3, 0.95), len(vals)


def halo_mask(alpha, box, shape, r0=1.5, r1=4.0):
    g = np.zeros(shape, np.uint8)
    x0, y0, x1, y1 = box
    g[y0:y1, x0:x1] = (alpha > 0.2).astype(np.uint8)
    d = cv2.distanceTransform(1 - g, cv2.DIST_L2, 5)
    s = np.clip((r1 - d) / (r1 - r0), 0, 1)
    return cv2.GaussianBlur(s.astype(np.float32), (0, 0), 0.6)


def run_chain(page, spec, orig_path, post):
    """typeset_medium.do_page with the ink switched off; returns the clean page and the composite call."""
    calls = []
    orig_render = pbh._orig_render

    def spy(text, box, fontfile, px, lhf=1.22):
        al, lines = orig_render(text, box, fontfile, px, lhf)
        if al is None:
            return al, lines
        calls.append(dict(box=list(box), px=px, lhf=lhf))
        return np.zeros_like(al), lines
    T.render = spy; M.T.render = spy
    T.MAX_PX = 12
    try:
        s = dict(spec)
        if orig_path:
            s['orig_path'] = orig_path
        if post is not None:
            s['post_erase'] = post
        im, got, area, npx = M.do_page(page, s, pbh.EN[page])
    finally:
        T.render = orig_render; M.T.render = orig_render
    return np.asarray(im.convert('RGB')).copy(), calls[-1] if calls else None


def build(page, mode, R0=1.5, R1=4.0, alpha_override=None, nopanel=False):
    plan = PLAN[page]
    spec = dict(BOXES[page])
    os.environ['ERASE'] = plan.get('erase', 'lama2'); os.environ.pop('GROW_ALWAYS', None)
    spec['art_keep'] = True
    if plan.get('text_box'):
        spec['text_box'] = plan['text_box']
    if 'panel_bottom' in spec and plan.get('text_box'):
        spec['panel_bottom'] = max(spec['panel_bottom'], plan['text_box'][3])
    O = pbh.orig(page)
    pr = plan['panel']
    call = pbh.call(page)
    info = {}
    if mode == 'ship':
        ext = os.path.join(pbh.TFIX, 'work', 'bb', 'orig_ext', page + '.png')
        m = (pbh.rgb(ext) != O).any(-1)
        post = (lambda cl: B.seam_blend(cl, pr, m)[0])
        clean, c = run_chain(page, spec, ext, post)
    elif mode == 'H':
        # Capcom's panel (measured top) stays; only the letters outside it get a halo
        C = paper_in(O, pr)
        top, r, n = real_top(O, pr[0], pr[2], pr[1] - 8, pr[1] + 12, C)
        top = top if top is not None else pr[1]
        a_fit, n2 = fit_alpha(O, top, pr[0], pr[2], C)
        a_ = alpha_override if alpha_override is not None else (a_fit if a_fit is not None else np.array([0.68, 0.66, 0.62]))
        al, _ = pbh.ink(page, c=call)
        S = halo_mask(al, call['box'], O.shape[:2], R0, R1)
        inside = np.zeros(O.shape[:2], bool); inside[top:pr[3], pr[0]:pr[2]] = True
        if not nopanel:
            S[inside] = 0
        info = dict(C=C.tolist(), top=top, top_r=r, alpha=np.round(a_, 3).tolist(), n_alpha=n2)

        def post(cl):
            out = cl.astype(float)
            out = out * (1 - S[..., None] * a_) + C * (S[..., None] * a_)
            return np.clip(out + 0.5, 0, 255).astype(np.uint8)
        clean, c = run_chain(page, spec, None, post)
    elif mode == 'E':
        ext_s = pbh.rgb(os.path.join(pbh.TFIX, 'work', 'bb', 'orig_ext', page + '.png'))
        m = (ext_s != O).any(-1)
        C = paper_in(O, pr)
        top, r, n = real_top(O, pr[0], pr[2], pr[1] - 8, pr[1] + 12, C)
        a_fit, n2 = (fit_alpha(O, top, pr[0], pr[2], C) if top is not None else (None, 0))
        if alpha_override is not None:
            a_ = alpha_override
        elif a_fit is not None and n2 >= 8 and a_fit.min() > 0.4:
            a_ = a_fit
        else:
            a_ = np.array([0.67, 0.66, 0.62])
        full_top = (top + 1) if top is not None else pr[1]
        # close a gap between the extension and Capcom's real (lower) panel top
        if m.any() and full_top > pr[1]:
            cols = np.where(m[pr[1] - 1])[0]
            m[pr[1]:full_top, cols] = True
        ext = O.astype(float)
        ext[m] = ext[m] * (1 - a_) + C * a_
        # Capcom's own edge: one row/column of about half coverage outside the full panel
        panel = m.copy(); panel[full_top:pr[3], pr[0]:pr[2]] = True
        vis = np.zeros_like(m); vis[VIS[1]:VIS[3], VIS[0]:VIS[2]] = True
        ring = cv2.dilate(panel.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~panel & vis
        # only next to the extension (Capcom's own edges keep their own half row)
        near_m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        ring &= near_m
        ha = a_ * 0.47
        ext[ring] = ext[ring] * (1 - ha) + C * ha
        ext = np.clip(ext + 0.5, 0, 255).astype(np.uint8)
        os.makedirs(os.path.join(W, 'ext'), exist_ok=True)
        ep = os.path.join(W, 'ext', page + '.png'); Image.fromarray(ext).save(ep)
        prf = [pr[0], full_top, pr[2], pr[3]]
        mm = m.copy()
        post = (lambda cl: B.seam_blend(cl, prf, mm)[0]) if m.any() else None
        clean, c = run_chain(page, spec, ep, post)
        info = dict(C=C.tolist(), top=top, alpha=np.round(a_, 3).tolist(), fit=None if a_fit is None else np.round(a_fit, 3).tolist(), n_alpha=n2, ring=int(ring.sum()), m=int(m.sum()))
    else:
        raise SystemExit('mode ' + mode)
    keep = np.ones(clean.shape[:2], bool); keep[VIS[1]:VIS[3], VIS[0]:VIS[2]] = False
    clean[keep] = O[keep]
    same_call = c is not None and c['box'] == call['box'] and c['px'] == call['px'] and abs(c['lhf'] - call['lhf']) < 1e-9
    info['call_same'] = same_call
    return clean, info


if __name__ == '__main__':
    page, mode = sys.argv[1], sys.argv[2]
    kw = dict(nopanel='nopanel' in sys.argv)
    if '--alpha' in sys.argv:
        kw['alpha_override'] = np.array([float(v) for v in sys.argv[sys.argv.index('--alpha') + 1].split(',')])
    cl, info = build(page, mode, **kw)
    out = pbh.compose(page, cl)
    os.makedirs(os.path.join(W, 'bgtest'), exist_ok=True)
    Image.fromarray(out).save(os.path.join(W, 'bgtest', '%s_%s.png' % (page, mode)))
    if mode == 'ship':
        print('ship repro vs final:', int((out != pbh.final(page)).any(-1).sum()), 'px differ', info)
    else:
        print(page, mode, info)
