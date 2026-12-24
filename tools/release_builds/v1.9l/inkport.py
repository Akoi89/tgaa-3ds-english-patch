# Shared "erase JP lettering with LaMa, ink Capcom's lettering in the JP ink colour" for same-layout PC twins.
import numpy as np, cv2
import lama_inpaint as LM


def shift(J, Pd, box, r=4):
    def edges(a):
        g = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
        return np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1))
    x0, y0, x1, y1 = box
    eJ, eP = edges(J), edges(Pd)
    best = None
    a = eJ[y0:y1, x0:x1]
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            s = eP[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
            c = (a * s).sum() / np.sqrt((a ** 2).sum() * (s ** 2).sum() + 1e-9)
            if best is None or c > best[0]:
                best = (float(c), dy, dx)
    return best


def erase(J, reg, thr=10, grow=3, core_thr=50, bgk=15, scale=2, dark_pct=None):
    """J uint8 RGB; reg bool region where lettering lives. Returns erased image, mask, JP ink colour."""
    Jf = J.astype(np.float32)
    L = Jf.mean(-1); bg = cv2.medianBlur(J, bgk).astype(np.float32).mean(-1)
    ink = reg & (bg - L > thr)
    core = reg & (bg - L > core_thr)
    inkcol = np.median(Jf[core], 0)
    if dark_pct is not None:     # ink colour from the darkest stroke cores only
        dk = (bg - L)[ink]
        sel = ink & (bg - L >= np.percentile(dk, 100 - dark_pct))
        inkcol = np.median(Jf[sel], 0)
    m = cv2.dilate(ink.astype(np.uint8), np.ones((grow, grow), np.uint8)) & reg
    ys, xs = np.where(reg)
    E = LM.inpaint(J, m, (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1), scale=scale)
    return E, m, inkcol


def coverage(P, reg_hi, out_hw, emb=1, bgk=29, core_thr=50, floor=0.08, d_pct=None):
    """P float RGB at PC res; reg_hi bool at PC res. -> coverage (out res) of the dark lettering."""
    LP = P.mean(-1); bgP = cv2.medianBlur(np.clip(P, 0, 255).astype(np.uint8), bgk).astype(np.float32).mean(-1)
    d = (bgP - LP) * reg_hi
    D = float(np.median(d[d > core_thr])) if (d > core_thr).any() else 60.0
    if d_pct is not None:
        D = float(np.percentile(d[d > core_thr], d_pct))
    a = np.clip(d / D, 0, 1)
    a[a < floor] = 0
    if emb > 1:
        a = cv2.dilate(a, np.ones((emb, emb), np.uint8))
    h, w = out_hw
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    a[a < floor] = 0
    return a, D


def ink(E, a, inkcol):
    return np.clip(E.astype(np.float32) * (1 - a[..., None]) + np.asarray(inkcol, np.float32) * a[..., None] + 0.5,
                   0, 255).astype(np.uint8)


def ratio(P, reg_hi, out_hw, bgk=29, floor=6.0, emb=1):
    """Multiplicative ink layer: per-channel P / paper(P) at PC res (1 outside the lettering), area-downscaled.
    Carries Capcom's own ink hue and stroke shading onto any paper."""
    bgP = cv2.medianBlur(np.clip(P, 0, 255).astype(np.uint8), bgk).astype(np.float32)
    R = np.clip(P / np.maximum(bgP, 1), 0, 1)
    d = (bgP.mean(-1) - P.mean(-1))
    keep = reg_hi & (d > floor)
    R[~keep] = 1
    if emb > 1:
        R = cv2.erode(R, np.ones((emb, emb), np.uint8))
    h, w = out_hw
    return cv2.resize(R, (w, h), interpolation=cv2.INTER_AREA)


def smooth_fill(J, m, sigma=5.0, iters=3):
    """Fill mask m on a near-flat paper by normalised convolution of the unmasked pixels (keeps the paper's own
    gradient, no texture invention). Repeated with growing sigma for wide holes."""
    out = J.astype(np.float32).copy()
    known = (~m.astype(bool)).astype(np.float32)
    for k in range(iters):
        s = sigma * (k + 1)
        num = cv2.GaussianBlur(out * known[..., None], (0, 0), s)
        den = cv2.GaussianBlur(known, (0, 0), s)[..., None]
        est = num / np.maximum(den, 1e-6)
        fill = (known < 0.5) & (den[..., 0] > 0.02)
        out[fill] = est[fill]
        known = np.maximum(known, fill.astype(np.float32))
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)
