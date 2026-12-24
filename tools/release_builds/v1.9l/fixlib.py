# -*- coding: utf-8 -*-
"""T1 image-fix helpers: read/write 3DS MT .tex (20-byte header + base level, Morton 8x8 tiles), encode with the
project's brute-force ETC1 encoder, second-decoder check, comparison sheets. Writes only under T1."""
import os, sys, struct, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(ROOT, 'testimony_pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'dlc_story_audit'))
sys.path.insert(0, os.path.join(ROOT, r'_gaps\image_audit_20261009'))
sys.path.insert(0, os.path.join(ROOT, r'_gaps\issue1_20261007\build_gui'))
sys.path.insert(0, os.path.join(ROOT, 'dlc_picturebook'))
sys.path.insert(0, os.path.join(ROOT, 'dlc_icons', 'tgaa2-en-patch'))
import dec                                   # first decoder (audit)
import etc1_enc
T1 = (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T1')
WK = os.path.join(T1, '_work')
SRC = os.path.join(WK, 'src')
MX = np.array([(i & 1) | ((i & 4) >> 1) | ((i & 16) >> 2) for i in range(64)])
MY = np.array([((i & 2) >> 1) | ((i & 8) >> 2) | ((i & 32) >> 3) for i in range(64)])


def raw(i, tag='jp'):
    return open(os.path.join(SRC, '%d_%s.tex' % (i, tag)), 'rb').read()


def img(i, tag='jp'):
    return np.asarray(Image.open(os.path.join(SRC, '%d_%s.png' % (i, tag))).convert('RGBA')).copy()


def tile(a):
    """(h, w, c) -> (h*w, c) in 8x8 Morton tile order."""
    h, w, c = a.shape
    t = a.reshape(h // 8, 8, w // 8, 8, c).transpose(0, 2, 1, 3, 4)   # th, tw, y, x, c
    out = np.empty((h // 8, w // 8, 64, c), a.dtype)
    for i in range(64):
        out[:, :, i] = t[:, :, MY[i], MX[i]]
    return out.reshape(-1, c)


def encode(hdr_blob, rgba, touch=None):
    """Encode rgba (h, w, 4 uint8) into the format of hdr_blob (header kept byte-exact). For ETC formats only
    blocks with touch set are re-encoded, the rest keep hdr_blob's own blocks."""
    fmt = hdr_blob[13]; w, h = dec.dims(hdr_blob)
    assert rgba.shape == (h, w, 4), (rgba.shape, w, h)
    hdr = hdr_blob[:20]; pay = hdr_blob[20:]
    if fmt == 3:
        p = tile(np.ascontiguousarray(rgba[..., ::-1])).tobytes()           # ABGR in memory
    elif fmt == 17:
        p = tile(np.ascontiguousarray(rgba[..., 2::-1])).tobytes()          # BGR
    elif fmt == 16:
        p = tile(rgba[..., 3:4]).tobytes()
    elif fmt == 14:
        a = tile(rgba[..., 3:4])[:, 0]
        q = np.clip((a.astype(np.int32) * 15 + 127) // 255, 0, 15).astype(np.uint8)
        p = (q[0::2] | (q[1::2] << 4)).tobytes()
    elif fmt in (11, 12):
        if touch is None:
            touch = np.ones((h, w), bool)
        if fmt == 12:
            base = pay
            src = rgba
        else:   # ETC1: wrap as ETC1A4 with opaque alpha, then strip the alpha halves
            nb = len(pay) // 8
            base = b''.join(b'\xff' * 8 + pay[k * 8:k * 8 + 8] for k in range(nb))
            src = rgba.copy(); src[..., 3] = 255
        out = etc1_enc.encode_rgba_search(src, base, w, h, touch_mask=touch)
        if fmt == 11:
            out = b''.join(out[k * 16 + 8:k * 16 + 16] for k in range(len(out) // 16))
        p = out
    else:
        raise ValueError('fmt %d' % fmt)
    assert len(p) == len(pay), (len(p), len(pay))
    return hdr + p


def decode1(blob):
    a, _ = dec.decode(blob)
    return a


def decode2(blob):
    """Second, independent decoder: texture_sweep (ETC1 colour), tex_view/tex_rgba8 (RGB8/RGBA8), tex3ds (A4),
    simple untile here for A8 and the ETC1A4 alpha nibbles."""
    import texture_sweep as ts, tex_view, tex3ds
    fmt = blob[13]; w, h = dec.dims(blob); pay = blob[20:]
    if fmt in (11, 12):
        rgb = ts.decode_etc1(pay, w, h, fmt == 12)
        al = np.full((h, w), 255, np.uint8)
        if fmt == 12:
            pos = 0
            for ty in range(0, h, 8):
                for tx in range(0, w, 8):
                    for by, bx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                        v = int.from_bytes(pay[pos:pos + 8], 'little'); pos += 16
                        for x in range(4):
                            for y in range(4):
                                al[ty + by + y, tx + bx + x] = ((v >> (4 * (x * 4 + y))) & 15) * 17
        return np.dstack([rgb, al])
    if fmt in (3, 17):
        return np.asarray(tex_view.preview(blob).convert('RGBA'))
    if fmt == 14:
        return np.asarray(tex3ds.decode(blob).convert('RGBA'))
    if fmt == 16:
        g = tex3ds._untile(np.frombuffer(pay[:w * h], np.uint8), w, h)
        return np.dstack([np.full_like(g, 255)] * 3 + [g])
    raise ValueError(fmt)


def psnr(a, b, vis=True):
    a = a.astype(np.float64); b = b.astype(np.float64)
    if vis:
        m = (a[..., 3] > 0) | (b[..., 3] > 0)
        d = (a - b)[m]
    else:
        d = (a - b).reshape(-1, 4)
    mse = (d ** 2).mean() if d.size else 0
    return (99.0 if mse == 0 else 10 * np.log10(255 ** 2 / mse)), int(np.abs(d).max()) if d.size else 0


_font = None


def _f():
    global _font
    if _font is None:
        try:
            _font = ImageFont.truetype('arial.ttf', 16)
        except Exception:
            _font = ImageFont.load_default()
    return _font


def sheet(out, pics, labels, scale=2, bg=(128, 128, 128), box=None):
    tiles = []
    for p, lab in zip(pics, labels):
        im = Image.fromarray(p)
        if box:
            im = im.crop(box)
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        b = Image.new('RGBA', (im.width, im.height + 22), bg + (255,))
        b.alpha_composite(im, (0, 22))
        ImageDraw.Draw(b).text((4, 2), lab, fill=(255, 255, 0, 255), font=_f())
        tiles.append(b.convert('RGB'))
    o = Image.new('RGB', (sum(t.width for t in tiles) + 8 * (len(tiles) - 1), max(t.height for t in tiles)), (255, 0, 255))
    x = 0
    for t in tiles:
        o.paste(t, (x, 0)); x += t.width + 8
    o.save(out)


def finish(i, new_rgba, touch=None, ext='tex', box=None, scale=2, alpha=None):
    """Encode from JP header + bytes, write <id>_new.png/.tex, cmp sheets, return dict for FIXES.tsv."""
    jp = raw(i, 'jp')
    blob = encode(jp, new_rgba, touch)
    enc_png = decode1(blob)
    d2 = decode2(blob)
    open(os.path.join(T1, '%d_new.%s' % (i, ext)), 'wb').write(blob)
    Image.fromarray(enc_png).save(os.path.join(T1, '%d_new.png' % i))
    p_enc, m_enc = psnr(new_rgba, enc_png)
    p_2, m_2 = psnr(enc_png, d2, vis=False)
    J, S = img(i, 'jp'), img(i, 'sh')
    if S.shape != J.shape:
        S = np.asarray(Image.fromarray(S).resize(J.shape[1::-1], Image.LANCZOS))
    sheet(os.path.join(T1, '%d_cmp.png' % i), [J, S, enc_png], ['JP', 'shipped', 'new (encoded)'], scale, box=box)
    if alpha is None:
        alpha = (J[..., 3] < 255).any() or (enc_png[..., 3] < 255).any()
    if alpha:
        a = os.path.join(WK, '_b.png'); b = os.path.join(WK, '_w.png')
        sheet(a, [J, S, enc_png], ['JP / black', 'shipped', 'new'], scale, (0, 0, 0), box)
        sheet(b, [J, S, enc_png], ['JP / white', 'shipped', 'new'], scale, (255, 255, 255), box)
        A, B = Image.open(a), Image.open(b)
        o = Image.new('RGB', (A.width, A.height + B.height + 8), (255, 0, 255)); o.paste(A, (0, 0)); o.paste(B, (0, A.height + 8))
        o.save(os.path.join(T1, '%d_cmp_bw.png' % i))
    sha = hashlib.sha256(blob).hexdigest()
    return dict(sha=sha, psnr_enc=round(p_enc, 2), maxerr_enc=m_enc, psnr_dec2=round(p_2, 2), maxerr_dec2=m_2)


INV = None


def inv(i):
    global INV
    if INV is None:
        INV = {}
        p = os.path.join(ROOT, r'_gaps\image_audit_20261009\INVENTORY.tsv')
        for line in open(p, encoding='utf-8').read().splitlines()[1:]:
            c = line.split('\t')
            if c[1] == 'TGAA1' and c[2] == 'update':
                INV[int(c[0])] = (c[3], c[4])
    return INV[i]


def record(i, verdict, method, fonts='', sha='', note='', check=''):
    import json
    p = os.path.join(WK, 'fixes.json')
    d = json.load(open(p)) if os.path.exists(p) else {}
    cont, mem = inv(i)
    d[str(i)] = dict(id=i, container=cont, member=mem, verdict=verdict, method=method, fonts=fonts, sha256=sha,
                     check=check, note=note)
    json.dump(d, open(p, 'w'), indent=1)
    rows = sorted(d.values(), key=lambda r: r['id'])
    cols = ['id', 'container', 'member', 'verdict', 'method', 'fonts', 'sha256', 'check', 'note']
    with open(os.path.join(T1, 'FIXES.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r[c]).replace('\t', ' ') for c in cols) + '\n')
