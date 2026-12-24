# -*- coding: utf-8 -*-
"""Shared helpers for the v1.9m image fixes (staging only)."""
import os, sys, struct, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.environ['TGAA_ROOT']
X = ROOT + r'\_gaps\image_pass2_20261010\_x'
OUT = ROOT + r'\_gaps\v19m\imgfix'
sys.path.insert(0, ROOT + r'\_gaps\image_audit_20261009')
sys.path.insert(0, ROOT + r'\dlc_icons\tgaa2-en-patch')
sys.path.insert(0, ROOT + r'\testimony_pipeline')
import dec                                  # noqa: E402
from dgs2tool.arc import parse_arc          # noqa: E402

PC = ROOT + r'\TGAAC Steam\nativeDX11x64'


def read_member(tree, member):
    """member 'c0/x/y.tex' or 'c0/archive/a.arc::inner/path.tex' -> bytes (None if absent)."""
    if '::' in member:
        arc, inner = member.split('::')
        p = os.path.join(X, tree, arc.replace('/', os.sep))
        if not os.path.exists(p):
            return None
        a = parse_arc(open(p, 'rb').read())
        for e in a['entries']:
            nm = e.name + ('' if e.name.endswith('.tex') else '.tex')
            if nm == inner or e.name == inner or e.name + '.tex' == inner:
                return e.data
        raise KeyError(inner)
    p = os.path.join(X, tree, member.replace('/', os.sep))
    return open(p, 'rb').read() if os.path.exists(p) else None


def jp_tree(game, member, dlc=False):
    if dlc:
        return 'JP1_dlc' if game == 1 else 'JP2_dlc'
    for t in (('JP1_upd', 'JP1_base') if game == 1 else ('JP2_upd', 'JP2_base')):
        if read_member(t, member) is not None:
            return t
    return None


def decode(b):
    a, note = dec.decode(b)
    if a is None:
        raise ValueError(note)
    return a


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tex_info(b):
    w, h = dec.dims(b)
    return dict(fmt=b[13], w=w, h=h, size=len(b), hdr=b[:20].hex())


def save(a, path):
    Image.fromarray(np.ascontiguousarray(a)).save(path)


def load(path):
    return np.array(Image.open(path).convert('RGBA'))


def checker_on_grey(a, scale=2, grey=128):
    """RGBA -> RGB composited on mid-grey, nearest-scaled."""
    a = a.astype(np.float32)
    al = a[..., 3:4] / 255.0
    rgb = a[..., :3] * al + grey * (1 - al)
    im = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def font(sz=14):
    for f in (r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def sheet(panels, labels, path, scale=2, grey=128, gap=12):
    ims = [checker_on_grey(p, scale, grey) for p in panels]
    W = sum(i.width for i in ims) + gap * (len(ims) + 1)
    H = max(i.height for i in ims) + 30 + gap
    out = Image.new('RGB', (W, H), (grey, grey, grey))
    d = ImageDraw.Draw(out); x = gap
    for im, lb in zip(ims, labels):
        d.text((x, 6), lb, fill=(255, 255, 0), font=font(16))
        out.paste(im, (x, 30)); x += im.width + gap
    out.save(path)


def crop(a, box):
    x0, y0, x1, y1 = box
    return a[y0:y1, x0:x1]


def zoom_sheet(panels, labels, box, path, scale=4):
    sheet([crop(p, box) for p in panels], labels, path, scale=scale)


def psnr(a, b, mask=None):
    d = (a.astype(np.float64) - b.astype(np.float64)) ** 2
    if mask is not None:
        d = d[mask]
    mse = d.mean()
    return 99.0 if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


# ---------------------------------------------------------------- encoding
import etc1_enc                              # noqa: E402
from etc1_enc import _enc_block_search, _block_err   # noqa: E402


def tile(img, w, h):
    """(h,w,bpp) -> flat Morton-tiled bytes (inverse of dec.untile)."""
    bpp = img.shape[2]
    th, tw = h // 8, w // 8
    t = img.reshape(th, 8, tw, 8, bpp)
    out = np.zeros((th, tw, 64, bpp), img.dtype)
    for i in range(64):
        out[:, :, i] = t[:, dec.MY[i], :, dec.MX[i]]
    return out.reshape(-1, bpp).tobytes()


def _etc1_rgb_search(rgba, base, w, h, touch, radius=2):
    import etcpak
    rgb = np.ascontiguousarray(rgba[..., :3].astype(np.uint8))
    lin = etcpak.compress_etc1_rgb(np.dstack([rgb, np.full((h, w), 255, np.uint8)]).tobytes(), w, h)
    bw = w // 4
    out = bytearray(base); p = 0; f = rgba.astype(np.float32)
    al = np.full((4, 4), 255.0, np.float32)
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            for by, bx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                if touch[ty + by:ty + by + 4, tx + bx:tx + bx + 4].any():
                    blk = f[ty + by:ty + by + 4, tx + bx:tx + bx + 4].copy(); blk[..., 3] = 255
                    hi, lo = _enc_block_search(blk[..., :3], al, radius)
                    i = ((ty + by) // 4) * bw + (tx + bx) // 4
                    q = struct.unpack('<Q', lin[i * 8:i * 8 + 8][::-1])[0]
                    ehi, elo = q >> 32, q & 0xFFFFFFFF
                    if _block_err(ehi, elo, blk) < _block_err(hi, lo, blk):
                        hi, lo = ehi, elo
                    out[p:p + 8] = struct.pack('<Q', (hi << 32) | lo)
                p += 8
    return bytes(out)


def encode_like(new, cur_tex, touch=None):
    """Encode RGBA `new` into the format/header/length of cur_tex; ETC blocks re-encoded only where touch
    (default: pixels that differ from the decoded cur_tex)."""
    fmt = cur_tex[13]; w, h = dec.dims(cur_tex); hdr = cur_tex[:20]; pay = cur_tex[20:]
    if touch is None:
        touch = np.any(decode(cur_tex) != new, -1)
    if fmt == 12:
        body = etc1_enc.encode_rgba_search(new, pay[:w * h], w, h, touch_mask=touch)
    elif fmt == 11:
        body = _etc1_rgb_search(new, pay[:w * h // 2], w, h, touch)
    elif fmt == 17:
        body = tile(np.ascontiguousarray(new[..., 2::-1]), w, h)
    elif fmt == 3:
        body = tile(np.ascontiguousarray(new[..., ::-1]), w, h)
    else:
        raise ValueError('fmt %d' % fmt)
    out = hdr + body + pay[len(body):]
    assert len(out) == len(cur_tex)
    return out


def finish(i, jp, cur, new, tex, zbox, extra=None, labels=('JP', 'shipped v1.9l', 'new')):
    """Write <i>_new.png/.tex, <i>_cmp.png (2x), <i>_zoom.png (4x of zbox); return metrics dict."""
    save(new, os.path.join(OUT, '%s_new.png' % i))
    open(os.path.join(OUT, '%s_new.tex' % i), 'wb').write(tex)
    rd0 = decode(tex)                       # sheets show what the game will show: the re-decoded .tex
    panels = [p for p in (jp, cur, rd0) if p is not None]
    labs = [l for p, l in zip((jp, cur, rd0), labels[:2] + ('new (.tex decoded)',)) if p is not None]
    sheet(panels, ['%s %s' % (i, l) for l in labs], os.path.join(OUT, '%s_cmp.png' % i), scale=2)
    zoom_sheet(panels, ['%s %s' % (i, l) for l in labs], zbox, os.path.join(OUT, '%s_zoom.png' % i), scale=4)
    rd = decode(tex)
    vis = new[..., 3] > 0
    d = np.abs(rd.astype(int) - new.astype(int))
    m = dict(id=i, fmt=tex[13], size=len(tex), sha256=sha(tex),
             max_err_rgb_visible=int(d[..., :3][vis].max()) if vis.any() else 0,
             max_err_alpha=int(d[..., 3].max()),
             psnr_rgba=round(psnr(rd, new), 2), psnr_rgb_visible=round(psnr(rd[..., :3], new[..., :3], vis), 2),
             changed_px_vs_shipped=int(np.any(rd != cur, -1).sum()))
    if extra:
        m.update(extra)
    return m


def q4(img):
    """Round alpha to the 4-bit steps ETC1A4 stores, so the PNG equals what the game shows."""
    out = img.copy()
    out[..., 3] = (np.round(img[..., 3].astype(np.float64) / 17) * 17).astype(np.uint8)
    return out


def lama_run(tag, rgb, mask, box, scales=(4, 2), clip=None):
    """LaMa via the CUDA venv in a subprocess (the venv has torch, the system python has etcpak).
    Two passes (scale 4 then 2) on the same thin mask; cached in tmp/<tag>_lama_*.npy keyed by inputs."""
    import subprocess, hashlib as hl
    key = hl.sha1(rgb.tobytes() + mask.astype(np.uint8).tobytes() + repr((box, scales, clip)).encode()).hexdigest()[:12]
    base = os.path.join(OUT, 'tmp', '%s_lama_%s' % (tag, key))
    if not os.path.exists(base + '_out.npy'):
        np.save(base + '_rgb.npy', rgb); np.save(base + '_mask.npy', mask.astype(np.uint8))
        subprocess.run([(os.environ['TGAA_WORK'] + '/_ext' + r'\_venvs\lama_cuda\Scripts\python.exe'), '-B', os.path.join(OUT, 'lama_job.py'),
                        base, repr(tuple(int(v) for v in box)), repr(tuple(scales)), repr(None if clip is None else tuple(int(v) for v in clip))], check=True)
    return np.load(base + '_out.npy')
