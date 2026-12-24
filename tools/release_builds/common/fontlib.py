"""Shared helpers: GFD 0x00010C06 parse, A4 atlas decode, word assembly, GPU-style resample."""
import struct, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
from a4 import decode_a4, dims, morton  # noqa

F = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\fonts')

def gfd_parse(b):
    magic, ver = struct.unpack_from('<4sI', b, 0)
    assert magic == b'GFD\0' and ver in (0x00010C06, 0x00010F06), hex(ver)
    if ver == 0x00010C06:
        hdr = struct.unpack_from('<4sI7i3f', b, 0)
        n = hdr[7]; declared = hdr[9]
        name_len = struct.unpack_from('<i', b, 48)[0]
        off = 48 + 4 + name_len + 1; esz = 16
        dimf = lambda t2: ((t2 >> 8) & 0xFFF, (t2 >> 20) & 0xFFF)
    else:
        hdr = struct.unpack_from('<4sI8i4f', b, 0)
        n = hdr[7]; declared = hdr[10]
        # name string sits after the header; locate it rather than trust a fixed offset
        ns = b.find(b'UI\\0_system')
        name_len = struct.unpack_from('<i', b, ns - 4)[0]
        off = ns + name_len + 1; esz = 20
        dimf = lambda t2: (t2 & 0xFFF, (t2 >> 12) & 0xFFF)
    g = {}
    for i in range(n):
        e = off + i * esz
        cp, t1, t2, t3 = struct.unpack_from('<4I', b, e)
        w, h = dimf(t2)
        g[cp] = dict(off=e, page=t1 & 0xFF, x=(t1 >> 8) & 0xFFF, y=(t1 >> 20) & 0xFFF,
                     w=w, h=h, adv=t3 & 0xFFF, t2=t2, t3=t3)
    return dict(n=n, declared=declared, off=off, glyphs=g, hdr=hdr, ver=ver)

def load_font(tag, name):
    gfd = gfd_parse(open(os.path.join(F, '%s__%s_jpn.gfd' % (tag, name)), 'rb').read())
    pages = {}
    for pg in range(3):
        p = os.path.join(F, '%s__%s_jpn_%02d_AM_NOMIP.tex' % (tag, name, pg))
        if os.path.exists(p):
            blob = open(p, 'rb').read()
            w, h = dims(blob)
            pages[pg] = decode_a4(blob, w, h)
    return gfd, pages

def cell(gfd, pages, ch):
    g = gfd['glyphs'][ord(ch)]
    im = pages[g['page']]
    return im.crop((g['x'], g['y'], g['x'] + g['w'], g['y'] + g['h'])), g

def word(gfd, pages, text, pad=2, space=None):
    """Assemble text at atlas scale; returns L image (alpha) and cell height."""
    glyphs = gfd['glyphs']
    ch_h = max(glyphs[ord(c)]['h'] for c in text if ord(c) in glyphs)
    x = pad
    parts = []
    for c in text:
        if ord(c) not in glyphs:
            x += space or ch_h // 3
            continue
        g = glyphs[ord(c)]
        parts.append((x, g))
        x += g['adv']
    out = Image.new('L', (x + pad, ch_h + 2 * pad), 0)
    for px, g in parts:
        im = pages[g['page']].crop((g['x'], g['y'], g['x'] + g['w'], g['y'] + g['h']))
        # alpha-max composite so overhangs do not erase
        region = out.crop((px, pad, px + g['w'], pad + g['h']))
        out.paste(Image.fromarray(np.maximum(np.asarray(region), np.asarray(im))), (px, pad))
    return out, ch_h

def gpu_resample(img, scale, mode='bilinear', phase=0.0):
    """Resample an L image by `scale` the way a GPU textured quad does:
    one sample per destination pixel centre, no area averaging.
    phase shifts the quad by a fraction of a destination pixel (0..1)."""
    a = np.asarray(img, np.float32)
    h, w = a.shape
    dw, dh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    ys = (np.arange(dh) + 0.5 + phase) / scale - 0.5
    xs = (np.arange(dw) + 0.5 + phase) / scale - 0.5
    if mode == 'nearest':
        yi = np.clip(np.round(ys).astype(int), 0, h - 1)
        xi = np.clip(np.round(xs).astype(int), 0, w - 1)
        return Image.fromarray(a[yi][:, xi].astype(np.uint8), 'L')
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1); y1 = np.clip(y0 + 1, 0, h - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1); x1 = np.clip(x0 + 1, 0, w - 1)
    fy = np.clip(ys - y0, 0, 1)[:, None]; fx = np.clip(xs - x0, 0, 1)[None, :]
    top = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    bot = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    r = top * (1 - fy) + bot * fy
    return Image.fromarray(np.clip(r + 0.5, 0, 255).astype(np.uint8), 'L')

def composite(alpha, fg=(255, 250, 235), bg=(150, 40, 30), shadow=None):
    """alpha L image -> RGB over a plate colour, optional (dx,dy,colour) shadow pass."""
    a = np.asarray(alpha, np.float32) / 255.0
    h, w = a.shape
    out = np.zeros((h, w, 3), np.float32) + np.array(bg, np.float32)
    if shadow:
        dx, dy, col = shadow
        s = np.zeros_like(a)
        s[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
        out = out * (1 - s[..., None]) + np.array(col, np.float32) * s[..., None]
    out = out * (1 - a[..., None]) + np.array(fg, np.float32) * a[..., None]
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), 'RGB')

def up(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)
