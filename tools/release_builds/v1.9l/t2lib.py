# -*- coding: utf-8 -*-
"""T2 image fix helpers. READ-ONLY on every input; writes only under the T2 folder."""
import os, sys, struct, hashlib, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AUD = (os.environ['TGAA_ROOT'] + r'\_gaps\image_audit_20261009')
OUT = (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T2')
ROOT = os.environ['TGAA_ROOT']
X = os.path.join(AUD, '_x')
PC = os.path.join(ROOT, r'TGAAC Steam\nativeDX11x64')
sys.path.insert(0, AUD)
sys.path.insert(0, os.path.join(ROOT, 'testimony_pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'dlc_story_audit'))
sys.path.insert(0, os.path.join(ROOT, 'dlc_picturebook'))
sys.path.insert(0, os.path.join(ROOT, r'dlc_icons\tgaa2-en-patch'))
import dec  # noqa
from dgs2tool.arc import parse_arc  # noqa

ROOTS = {
    ('JP', 'update'): ['JP2_upd', 'JP2_base'], ('SH', 'update'): ['SH2_upd', 'JP2_base'],
    ('FAN', 'update'): ['FAN2_upd', 'JP2_base'],
    ('JP', 'DLC'): ['JP2_dlc'], ('SH', 'DLC'): ['SH2_dlc'], ('FAN', 'DLC'): ['FAN2_dlc'],
}


def _inv():
    rows = {}
    with open(os.path.join(AUD, 'INVENTORY.tsv'), encoding='utf-8') as f:
        hdr = f.readline().rstrip('\n').split('\t')
        for ln in f:
            c = ln.rstrip('\n').split('\t')
            rows[int(c[0])] = dict(zip(hdr, c))
    return rows


INV = _inv()


def raw(label, iid):
    """label JP / SH / FAN -> the effective .tex bytes for inventory id iid."""
    r = INV[iid]
    cont, mem = r['container'], r['member']
    for root in ROOTS[(label, r['title'])]:
        if cont == '-':
            p = os.path.join(X, root, mem)
            if os.path.exists(p):
                return open(p, 'rb').read()
        else:
            p = os.path.join(X, root, cont)
            if os.path.exists(p):
                a = parse_arc(open(p, 'rb').read())
                for e in a['entries']:
                    if e.name.replace('\\', '/') == mem:
                        return e.data
    raise FileNotFoundError('%s %d %s %s' % (label, iid, cont, mem))


def pc_raw(path, member=None):
    """Chronicles PC file: path relative to nativeDX11x64 (arc or loose), member inside arc."""
    b = open(os.path.join(PC, path), 'rb').read()
    if member is None:
        return b
    a = parse_arc(b)
    for e in a['entries']:
        if e.name.replace('\\', '/').lower() == member.lower():
            return e.data
    raise FileNotFoundError(member)


def pc_rgba(blob):
    import pctex_rgba
    return np.asarray(pctex_rgba.decode(blob))


def decode(b):
    img, note = dec.decode(b)
    if img is None:
        raise ValueError(note)
    return img


def fmt(b):
    return b[13]


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- encoders
def _tile_rows(img, bpp):
    """(h,w,bpp) -> Morton 8x8 tiled flat bytes (inverse of dec.untile)."""
    h, w = img.shape[:2]
    out = np.zeros((h // 8, w // 8, 64, bpp), np.uint8)
    t = img.reshape(h // 8, 8, w // 8, 8, bpp)
    for i in range(64):
        out[:, :, i] = t[:, dec.MY[i], :, dec.MX[i]]
    return out.reshape(-1).tobytes()


def encode(rgba, base_blob, touch=None):
    """Encode rgba into the base blob's format and header; for ETC formats only blocks with touch set are
    re-encoded (others keep the base bytes). Returns the full .tex bytes."""
    f = base_blob[13]
    w, h = dec.dims(base_blob)
    hdr = base_blob[:20]
    pay = base_blob[20:]
    assert rgba.shape[:2] == (h, w), (rgba.shape, w, h)
    if f == 3:
        body = _tile_rows(rgba[:, :, ::-1].copy(), 4)
        return hdr + body + pay[len(body):]
    if f == 17:
        body = _tile_rows(rgba[:, :, 2::-1].copy(), 3)
        return hdr + body + pay[len(body):]
    if f in (11, 12):
        if touch is None:
            touch = np.ones((h, w), bool)
        return hdr + etc_encode(rgba, pay, w, h, touch, alpha=(f == 12))
    if f == 16:
        body = _tile_rows(rgba[:, :, 3:4].copy(), 1)
        return hdr + body + pay[len(body):]
    if f == 14:
        flat = np.frombuffer(_tile_rows((rgba[:, :, 3:4].astype(np.int32) + 8) // 17, 1), np.uint8)
        flat = np.clip(flat, 0, 15)
        body = (flat[0::2] | (flat[1::2] << 4)).astype(np.uint8).tobytes()
        return hdr + body + pay[len(body):]
    raise ValueError('fmt %d' % f)


def etc_encode(rgba, base_pay, w, h, touch, alpha):
    """Brute-force search encoder (etc1_enc._enc_block_search + etcpak fallback, the encode_rgba_search
    recipe) for ETC1 (8 B blocks) and ETC1A4 (16 B blocks)."""
    import etc1_enc
    if alpha:
        return etc1_enc.encode_rgba_search(rgba, base_pay, w, h, touch_mask=touch)
    import etcpak
    rgb = np.ascontiguousarray(rgba[..., :3].astype(np.uint8))
    full = np.dstack([rgb, np.full((h, w), 255, np.uint8)])
    lin = etcpak.compress_etc1_rgb(full.tobytes(), w, h)
    bw = w // 4
    out = bytearray(base_pay); p = 0
    f = np.dstack([rgba[..., :3], np.full((h, w), 255, np.uint8)]).astype(np.float32)
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            for by, bx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                m = touch[ty + by:ty + by + 4, tx + bx:tx + bx + 4]
                if m.any():
                    blk = f[ty + by:ty + by + 4, tx + bx:tx + bx + 4]
                    hi, lo = etc1_enc._enc_block_search(blk[..., :3], blk[..., 3], 2)
                    i = ((ty + by) // 4) * bw + (tx + bx) // 4
                    q = struct.unpack('<Q', lin[i * 8:i * 8 + 8][::-1])[0]
                    ehi, elo = q >> 32, q & 0xFFFFFFFF
                    if etc1_enc._block_err(ehi, elo, blk) < etc1_enc._block_err(hi, lo, blk):
                        hi, lo = ehi, elo
                    out[p:p + 8] = struct.pack('<Q', (hi << 32) | lo)
                p += 8
    return bytes(out)


def block_touch(diff_mask, pad=0):
    """Expand a pixel mask to whole 4x4 blocks (optionally padded by pad blocks)."""
    h, w = diff_mask.shape
    b = diff_mask.reshape(h // 4, 4, w // 4, 4).any(axis=(1, 3))
    if pad:
        import cv2
        b = cv2.dilate(b.astype(np.uint8), np.ones((2 * pad + 1, 2 * pad + 1), np.uint8)) > 0
    return np.repeat(np.repeat(b, 4, 0), 4, 1)


# ---------------------------------------------------------------- second decoder check
def second_decode(blob):
    """Independent decoders from testimony_pipeline (etc1a4.py block decoder, tex_rgba8.py detile)."""
    import etc1a4, tex_rgba8
    f = blob[13]; w, h = dec.dims(blob); pay = blob[20:]
    if f in (11, 12):
        rgb, a = etc1a4.decode(pay, w, h, alpha=(f == 12))
        return np.dstack([rgb, a])
    if f == 3:
        rgb, a = tex_rgba8.decode_rgba8(blob)
        return np.dstack([rgb, a])
    if f == 17:
        rgb = tex_rgba8.decode_rgb8(blob)
        return np.dstack([rgb, np.full((h, w), 255, np.uint8)])
    if f == 16:
        g = tex_rgba8.detile(pay, w, h, 1)[:, :, 0]
        return np.dstack([np.full_like(g, 255)] * 3 + [g])
    if f == 14:
        raw4 = np.frombuffer(pay[:w * h // 2], np.uint8)
        px = np.empty(w * h, np.uint8); px[0::2] = raw4 & 15; px[1::2] = raw4 >> 4
        g = (tex_rgba8.detile(px.tobytes(), w, h, 1)[:, :, 0].astype(np.int32) * 17).astype(np.uint8)
        return np.dstack([np.full_like(g, 255)] * 3 + [g])
    raise ValueError('fmt %d' % f)


def psnr(a, b, mask=None):
    a = a.astype(np.float64); b = b.astype(np.float64)
    d = (a - b) ** 2
    ad = np.abs(a - b)
    if mask is not None:
        d = d[mask]; ad = ad[mask]
    mse = d.mean() if d.size else 0.0
    return (99.0 if mse == 0 else 10 * np.log10(255 * 255 / mse)), int(ad.max() if ad.size else 0)


# ---------------------------------------------------------------- comparison sheets
def _font(sz=14):
    try:
        return ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', sz)
    except Exception:
        return ImageFont.load_default()


def comp(img, bg):
    a = img[..., 3:4].astype(np.float32) / 255
    out = img[..., :3].astype(np.float32) * a + np.array(bg, np.float32) * (1 - a)
    return out.astype(np.uint8)


def sheet(path, panels, labels, bg=(128, 128, 128), scale=2, crop=None):
    """panels: list of RGBA arrays (same size). crop (x0,y0,x1,y1) optional. Writes PNG."""
    ims = []
    for p in panels:
        if crop:
            p = p[crop[1]:crop[3], crop[0]:crop[2]]
        c = comp(p, bg)
        im = Image.fromarray(c).resize((c.shape[1] * scale, c.shape[0] * scale), Image.NEAREST)
        ims.append(im)
    gap = 8; top = 22
    W = sum(i.width for i in ims) + gap * (len(ims) + 1)
    H = max(i.height for i in ims) + top + gap
    s = Image.new('RGB', (W, H), (60, 60, 60))
    d = ImageDraw.Draw(s)
    x = gap
    for im, lab in zip(ims, labels):
        s.paste(im, (x, top))
        d.text((x, 3), lab, fill=(255, 255, 255), font=_font())
        x += im.width + gap
    s.save(path)


def sheets(iid, jp, sh, new, alpha=None, crop=None, scale=2):
    p = os.path.join(OUT, '%d_cmp.png' % iid)
    sheet(p, [jp, sh, new], ['JP', 'shipped', 'new'], crop=crop, scale=scale)
    if alpha is None:
        alpha = (jp[..., 3] < 255).any() or (new[..., 3] < 255).any()
    if alpha:
        a = os.path.join(OUT, '%d_cmp_k.png' % iid); b = os.path.join(OUT, '%d_cmp_w.png' % iid)
        sheet(a, [jp, sh, new], ['JP on black', 'shipped', 'new'], bg=(0, 0, 0), crop=crop, scale=scale)
        sheet(b, [jp, sh, new], ['JP on white', 'shipped', 'new'], bg=(255, 255, 255), crop=crop, scale=scale)
        ia, ib = Image.open(a), Image.open(b)
        s = Image.new('RGB', (max(ia.width, ib.width), ia.height + ib.height))
        s.paste(ia, (0, 0)); s.paste(ib, (0, ia.height))
        s.save(os.path.join(OUT, '%d_cmp_bw.png' % iid))
        os.remove(a); os.remove(b)
    return p


def save_png(arr, path):
    Image.fromarray(arr.astype(np.uint8), 'RGBA' if arr.shape[2] == 4 else 'RGB').save(path)


def crop_png(arr, box, scale, path, bg=(128, 128, 128)):
    c = comp(arr[box[1]:box[3], box[0]:box[2]], bg)
    Image.fromarray(c).resize((c.shape[1] * scale, c.shape[0] * scale), Image.NEAREST).save(path)


def finish(iid, new_rgba, base_blob, touch=None, ext='tex', note=''):
    """Encode, save new png + encoded file, re-decode with dec and with the second decoder, return dict."""
    blob = encode(new_rgba, base_blob, touch)
    assert len(blob) == len(base_blob)
    open(os.path.join(OUT, '%d_new.%s' % (iid, ext)), 'wb').write(blob)
    d1 = decode(blob)
    save_png(new_rgba, os.path.join(OUT, '%d_new.png' % iid))
    save_png(d1, os.path.join(OUT, '%d_new_decoded.png' % iid))
    vis = d1[..., 3] > 0 if base_blob[13] in (3, 12) else np.ones(d1.shape[:2], bool)
    p1 = psnr(d1, new_rgba, vis)
    try:
        d2 = second_decode(blob)
        p2 = psnr(d2, new_rgba, vis)
        p2 = 'second decoder: max diff vs dec.py %d; PSNR vs new.png %.1f dB max err %d' % (
            int(np.abs(d2.astype(int) - d1.astype(int)).max()), p2[0], p2[1])
    except Exception as ex:
        p2 = 'second decoder failed: %r' % ex
    return dict(sha=sha(blob), psnr_png=p1, second=p2, decoded=d1, blob=blob)


FIXCOLS = ['id', 'container', 'member', 'verdict', 'method', 'fonts', 'sha256', 'note']


def record(iid, verdict, method, fonts, shaval, note):
    p = os.path.join(OUT, 'FIXES.tsv')
    rows = {}
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8').read().splitlines()[1:]:
            c = ln.split('\t'); rows[int(c[0])] = c
    r = INV.get(iid, {})
    rows[iid] = [str(iid), r.get('container', ''), r.get('member', ''), verdict, method, fonts, shaval, note.replace('\t', ' ')]
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(FIXCOLS) + '\n')
        for k in sorted(rows):
            f.write('\t'.join(rows[k]) + '\n')
