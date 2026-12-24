# Render a word as a coverage map (supersampled, thickened, rotated) to ink onto a plate.
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
FONTS = {'inkfree': r'C:\Windows\Fonts\Inkfree.ttf', 'segoeprb': r'C:\Windows\Fonts\segoeprb.ttf',
         'segoescb': r'C:\Windows\Fonts\segoescb.ttf', 'segoepr': r'C:\Windows\Fonts\segoepr.ttf'}


def word(text, font, px, angle_deg, stroke=0.0, ss=4, squeeze=1.0):
    """-> coverage float32 (h, w) at 1x, centred; px = font size at 1x; angle ccw degrees; stroke = extra
    stroke half-width at 1x (px); squeeze = horizontal scale."""
    f = ImageFont.truetype(FONTS.get(font, font), int(round(px * ss)))
    l, t, r, b = f.getbbox(text)
    pad = int(px * ss)
    W, H = r - l + 2 * pad, b - t + 2 * pad
    im = Image.new('L', (W, H), 0)
    sw = int(round(stroke * ss))
    ImageDraw.Draw(im).text((pad - l, pad - t), text, font=f, fill=255, stroke_width=sw, stroke_fill=255)
    if squeeze != 1.0:
        im = im.resize((int(W * squeeze), H), Image.LANCZOS)
    im = im.rotate(angle_deg, resample=Image.BICUBIC, expand=True)
    a = np.asarray(im).astype(np.float32) / 255.0
    ys, xs = np.where(a > 0.01)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape
    h1, w1 = int(np.ceil(h / ss)), int(np.ceil(w / ss))
    a = np.pad(a, ((0, h1 * ss - h), (0, w1 * ss - w)))
    return a.reshape(h1, ss, w1, ss).mean((1, 3))


def place(plate_shape, cov, cx, cy):
    acc = np.zeros(plate_shape[:2], np.float32)
    h, w = cov.shape
    x0 = int(round(cx - w / 2)); y0 = int(round(cy - h / 2))
    acc[y0:y0 + h, x0:x0 + w] = cov
    return acc
