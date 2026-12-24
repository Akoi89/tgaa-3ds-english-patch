# -*- coding: utf-8 -*-
"""Strip the Japanese brush strokes off the sce08 score-sheet textures.

The paper grain, sepia cast, lighting falloff, perspective and depth of field are
already baked into Capcom's plate and must survive untouched. So this does not
rebuild the photograph -- it removes only the ink and puts paper back where the
ink was.

Method
------
1. Paper estimate: grey-scale morphological close on a median-smoothed copy,
   radius wider than the widest brush stroke. Dark thin features vanish, the
   lighting gradient does not. The median pass matters -- the paper grain is
   high amplitude, and without it every grain trough crosses the ink threshold
   and the mask swallows the whole sheet.

2. Ink mask: (paper estimate - image) over a threshold, confined to a
   quadrilateral covering the sheet's text area, so the desk, the sheet's edge
   shadow and the frame vignette are never candidates. The threshold is lower
   over the top band, where Capcom's depth of field puts the first entry out of
   focus and its strokes are low contrast.

3. Fill: normalised convolution -- a Gaussian average of the *unmasked paper
   inside the quad only*. Donors are restricted that way because the cream frame
   sits directly above and below the text area, and letting it donate bleaches
   the top and bottom edges. This beats both cv2.inpaint (which floods the dark
   frame shadow with bright paper from above) and a morphological fill (whose
   dilate step leaves a bright ghost of every glyph).

4. Grain: re-added over the repair only, matched to the local high-frequency
   amplitude measured off clean paper, so the fill does not read as smooth.

Run:  python tools/strip_scoresheet_ink.py
"""
import os
import cv2
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc', '_event_png', '_trimmed')
OUT = os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc', '_event_png', '_plate')

# radius : close radius, must exceed the widest brush stroke
# thresh : darkness below the paper estimate that counts as ink
# bands  : (y0, y1, thresh) overrides -- lower over the out-of-focus first
#          entry, higher over the frame's inner shadow at the bottom, where only
#          the darkest glyph cores should be touched
# quad   : sheet text area; nothing outside it is masked, and nothing outside it
#          donates to the fill
# sigma  : fill reach; must bridge a dilated stroke but stay local enough to
#          follow the creases
JOBS = {
    'EVENT8_05_01_big': dict(radius=22, thresh=14, dilate=3, sigma=8,
                             bands=[(0, 140, 8), (450, 512, 12)],
                             quad=[(130, 32), (730, 32), (815, 487), (130, 487)]),
    # thresh 8 / dilate 3 rather than the big texture's halved values: Capcom
    # rendered this separately, and its own antialiasing lowers stroke contrast,
    # so a proportional threshold leaves the strokes only partly caught.
    'EVENT8_05_01':     dict(radius=11, thresh=8, dilate=3, sigma=4,
                             bands=[(0, 70, 8), (225, 256, 12)],
                             quad=[(65, 16), (365, 16), (407, 243), (65, 243)]),
    'EVENT8_05_02':     dict(radius=34, thresh=14, dilate=4, sigma=12,
                             bands=[],
                             quad=[(0, 0), (385, 0), (420, 255), (0, 255)]),
}


FEATHER = 2.5      # px, softness of the fill-to-original transition

# Rows where the fill must come from a per-row median rather than a 2-D average.
# The frame's inner shadow at the bottom varies with y ONLY, and the cut fourth
# line sits inside it. A normalised convolution there has too little clean paper
# in-row to level against, so lowering the ink threshold to catch the glyph
# remnants bleaches the shadow (band mean 156 -> 177, std 67 -> 54). Taking each
# row's own median of unmasked pixels reproduces the shadow exactly, because a
# horizontal line across it is flat by construction.
ROW_MEDIAN_BANDS = {'EVENT8_05_01_big': [(440, 512)],
                    'EVENT8_05_01': [(220, 256)]}


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def ink_mask(gray, radius, thresh, dilate, bands, quad):
    smooth = cv2.medianBlur(gray, 5)
    paper = cv2.morphologyEx(smooth, cv2.MORPH_CLOSE, disk(radius))
    diff = paper.astype(np.int16) - smooth.astype(np.int16)

    t = np.full(gray.shape, thresh, np.int16)
    for y0, y1, tb in bands:
        t[y0:y1] = tb

    region = np.zeros(gray.shape, np.uint8)
    cv2.fillPoly(region, [np.array(quad, np.int32)], 1)

    m = ((diff > t) & (region > 0)).astype(np.uint8)
    return cv2.dilate(m, disk(dilate)), paper, region


def normconv(img, weight, sigma):
    """Gaussian average of img over weight>0 only."""
    den = cv2.GaussianBlur(weight, (0, 0), sigma) + 1e-6
    if img.ndim == 2:
        return cv2.GaussianBlur(img * weight, (0, 0), sigma) / den
    return np.dstack([cv2.GaussianBlur(img[:, :, c] * weight, (0, 0), sigma) / den
                      for c in range(img.shape[2])])


def row_dc(img, fill, donor, min_px=20, smooth=3.0):
    """Per-row brightness correction for the fill.

    An isotropic average cannot know that the sheet's shading changes fast
    vertically -- across the frame's inner shadow at the top and bottom edges it
    borrows from rows that are simply brighter, and the repair reads as a bleached
    band. Every row still has clean paper between the strokes, so measure the
    fill's error against that row's own clean pixels and take it out. Rows with
    too little clean data are interpolated from their neighbours.
    """
    h = img.shape[0]
    off = np.zeros((h, 3), np.float32)
    have = np.zeros(h, bool)
    for y in range(h):
        sel = donor[y] > 0
        if sel.sum() >= min_px:
            off[y] = (img[y][sel] - fill[y][sel]).mean(axis=0)
            have[y] = True
    if not have.any():
        return fill
    ys = np.nonzero(have)[0]
    for c in range(3):
        off[:, c] = np.interp(np.arange(h), ys, off[ys, c])
        off[:, c] = cv2.GaussianBlur(off[:, c].reshape(-1, 1), (0, 0), smooth).ravel()
    return fill + off[:, None, :]


def strip(name, radius, thresh, dilate, sigma, bands, quad):
    img = cv2.imread(os.path.join(SRC, name + '.png'), cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mask, _, region = ink_mask(gray, radius, thresh, dilate, bands, quad)

    donor = ((mask == 0) & (region > 0)).astype(np.float32)
    fill = normconv(img.astype(np.float32), donor, sigma)
    fill = row_dc(img.astype(np.float32), fill, donor)

    for y0, y1 in ROW_MEDIAN_BANDS.get(name, []):
        for y in range(y0, min(y1, img.shape[0])):
            sel = donor[y] > 0
            if sel.sum() >= 8:
                fill[y] = np.median(img[y][sel].astype(np.float32), axis=0)

    # grain amplitude from clean paper, mean|x| -> sigma for a normal
    hi = gray.astype(np.float32) - cv2.medianBlur(gray, 5).astype(np.float32)
    amp = normconv(np.abs(hi), donor, 20.0) * 1.253

    rng = np.random.default_rng(0xA5C0)
    noise = rng.standard_normal(gray.shape).astype(np.float32)
    noise = cv2.GaussianBlur(noise, (0, 0), 0.6)
    noise /= noise.std()
    fill = fill + (noise * amp)[:, :, None]

    # Feather the composite. A binary switch between fill and original puts a
    # hard edge along the mask outline: the fill is tonally close but never
    # exact, so the boundary reads as a ragged seam -- visible along the top
    # frame edge and as light nibbles at the bottom. Blending over a few pixels
    # hides the residual difference without softening the repair itself.
    # Feather OUTWARD only. Blurring the mask alone never reaches alpha=1 in the
    # middle of a thin stroke, so the original ink bleeds back through at partial
    # opacity -- invisible at EVENT8_05_01_big's stroke widths, but it ghosted the
    # entire half-scale sheet, where the strokes are half as wide. Taking the max
    # with the binary mask keeps the interior fully replaced and softens only the
    # boundary.
    hard = (mask > 0).astype(np.float32)
    alpha = np.maximum(hard, cv2.GaussianBlur(hard, (0, 0), FEATHER))
    alpha = np.clip(alpha, 0, 1)[:, :, None]
    out = (img.astype(np.float32) * (1 - alpha)
           + np.clip(fill, 0, 255) * alpha).astype(np.uint8)

    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(os.path.join(OUT, name + '_plate.png'), out)

    overlay = img.copy()
    overlay[mask > 0] = (0, 0, 255)
    cv2.polylines(overlay, [np.array(quad, np.int32)], True, (0, 255, 0), 1)
    cv2.imwrite(os.path.join(OUT, name + '_diag.png'), np.vstack([img, overlay, out]))
    return mask, img


if __name__ == '__main__':
    for name, kw in JOBS.items():
        mask, img = strip(name, **kw)
        print('%-18s %-9s ink %5.2f%%' %
              (name, '%dx%d' % img.shape[1::-1], 100.0 * mask.sum() / mask.size))
    print('plates in', OUT)
