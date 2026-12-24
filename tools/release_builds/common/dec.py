# -*- coding: utf-8 -*-
"""IMG1 decoder: 3DS MT Framework .tex (base mip level) and .icn -> RGBA uint8 (h, w, 4), vectorised numpy.
Formats (header byte +13), settled by payload bytes/pixel and by rendering (2026-10-09): 3 RGBA8 (4 B/px),
17 (=0x11) RGB8 (3 B/px), 11 ETC1 (0.5 B/px), 12 ETC1A4 (1 B/px; NOT LA44, the 2026-08-29 sweep read it wrongly),
16 8bpp mask (white + alpha = value), 14 4bpp mask (white + alpha, low nibble first pixel). .icn = 48x48 RGB565.
Anything else returns (None, 'unsupported fmt N').
"""
import struct
import numpy as np

MX = np.array([(i & 1) | ((i & 4) >> 1) | ((i & 16) >> 2) for i in range(64)])
MY = np.array([((i & 2) >> 1) | ((i & 8) >> 2) | ((i & 32) >> 3) for i in range(64)])
MOD = np.array([[2, 8, -2, -8], [5, 17, -5, -17], [9, 29, -9, -29], [13, 42, -13, -42],
                [18, 60, -18, -60], [24, 80, -24, -80], [33, 106, -33, -106], [47, 183, -47, -183]], np.int32)


def dims(b):
    v = struct.unpack_from('<I', b, 8)[0]
    bits = [i for i in range(32) if v >> i & 1]
    w = [i for i in bits if 6 <= i <= 18]; h = [i for i in bits if 19 <= i <= 31]
    return (1 << (w[0] - 6)) if w else 0, (1 << (h[0] - 19)) if h else 0


def untile(flat, w, h):
    """flat: (w*h, bpp) in 8x8 Morton tile order, tiles row-major -> (h, w, bpp)."""
    bpp = flat.shape[1]
    W = (w + 7) // 8 * 8; H = (h + 7) // 8 * 8
    th, tw = H // 8, W // 8
    tiles = flat[:H * W].reshape(th, tw, 64, bpp)
    out = np.zeros((th, 8, tw, 8, bpp), flat.dtype)
    for i in range(64):
        out[:, MY[i], :, MX[i]] = tiles[:, :, i]
    return out.reshape(H, W, bpp)[:h, :w]


def _need(pay, n):
    if len(pay) < n:
        raise ValueError('short payload %d < %d' % (len(pay), n))


def etc1(pay, w, h, alpha):
    bs = 16 if alpha else 8
    W = (w + 7) // 8 * 8; H = (h + 7) // 8 * 8
    th, tw = H // 8, W // 8
    _need(pay, th * tw * 4 * bs)
    blk = np.frombuffer(pay[:th * tw * 4 * bs], np.uint8).reshape(th, tw, 4, bs)
    cb = np.ascontiguousarray(blk[..., bs - 8:]).view('<u8')[..., 0].astype(np.uint64)   # (th,tw,4)
    q = (cb & np.uint64(0xFFFFFFFF)).astype(np.uint32)
    b4 = ((cb >> np.uint64(32)) & np.uint64(255)).astype(np.int32)
    b5 = ((cb >> np.uint64(40)) & np.uint64(255)).astype(np.int32)
    b6 = ((cb >> np.uint64(48)) & np.uint64(255)).astype(np.int32)
    b7 = ((cb >> np.uint64(56)) & np.uint64(255)).astype(np.int32)
    diff = (b4 >> 1) & 1; flip = b4 & 1
    t1 = (b4 >> 5) & 7; t2 = (b4 >> 2) & 7

    def x5(x): return (x << 3) | (x >> 2)

    def sd(x):
        x = x & 7
        return np.where(x & 4, x - 8, x)
    r5, g5, l5 = b7 >> 3, b6 >> 3, b5 >> 3
    dc1 = np.stack([x5(r5), x5(g5), x5(l5)], -1)
    dc2 = np.stack([x5((r5 + sd(b7)) & 31), x5((g5 + sd(b6)) & 31), x5((l5 + sd(b5)) & 31)], -1)
    ic1 = np.stack([(b7 >> 4) * 17, (b6 >> 4) * 17, (b5 >> 4) * 17], -1)
    ic2 = np.stack([(b7 & 15) * 17, (b6 & 15) * 17, (b5 & 15) * 17], -1)
    d = diff.astype(bool)[..., None]
    c1 = np.where(d, dc1, ic1); c2 = np.where(d, dc2, ic2)             # (th,tw,4,3)
    rgb = np.zeros((th, tw, 4, 4, 4, 3), np.uint8)                       # th,tw,subblock,y,x,c
    al = np.full((th, tw, 4, 4, 4), 255, np.uint8)
    if alpha:
        ab = np.ascontiguousarray(blk[..., :8]).view('<u8')[..., 0].astype(np.uint64)
    for y in range(4):
        for x in range(4):
            bit = x * 4 + y
            lsb = ((q >> np.uint32(bit)) & 1).astype(np.int32)
            msb = ((q >> np.uint32(bit + 16)) & 1).astype(np.int32)
            idx = msb * 2 + lsb
            sb2 = (flip == 1) & (y >= 2) | (flip == 0) & (x >= 2)
            t = np.where(sb2, t2, t1)
            base = np.where(sb2[..., None], c2, c1)
            m = MOD[t, idx]
            rgb[:, :, :, y, x] = np.clip(base + m[..., None], 0, 255)
            if alpha:
                al[:, :, :, y, x] = (((ab >> np.uint64(4 * bit)) & np.uint64(15)) * np.uint64(17)).astype(np.uint8)
    # sub-block order TL,TR,BL,BR inside the 8x8 tile
    out = np.zeros((th, 8, tw, 8, 4), np.uint8)
    for s, (by, bx) in enumerate(((0, 0), (0, 4), (4, 0), (4, 4))):
        out[:, by:by + 4, :, bx:bx + 4, :3] = rgb[:, :, s].transpose(0, 2, 1, 3, 4)
        out[:, by:by + 4, :, bx:bx + 4, 3] = al[:, :, s].transpose(0, 2, 1, 3)
    return out.reshape(H, W, 4)[:h, :w]


def decode(b):
    """-> (rgba (h,w,4) uint8 or None, note)"""
    if b[:4] != b'TEX\x00':
        return None, 'no TEX magic'
    fmt = b[13]
    w, h = dims(b)
    if not w or not h:
        return None, 'bad dims fmt %d' % fmt
    pay = b[20:]
    try:
        if fmt == 3:
            _need(pay, w * h * 4)
            a = untile(np.frombuffer(pay[:w * h * 4], np.uint8).reshape(-1, 4), w, h)
            return np.ascontiguousarray(a[:, :, ::-1]), 'RGBA8'
        if fmt == 17:
            _need(pay, w * h * 3)
            a = untile(np.frombuffer(pay[:w * h * 3], np.uint8).reshape(-1, 3), w, h)
            return np.dstack([a[:, :, ::-1], np.full((h, w, 1), 255, np.uint8)]), 'RGB8'
        if fmt == 12:
            return etc1(pay, w, h, True), 'ETC1A4'
        if fmt == 11:
            return etc1(pay, w, h, False), 'ETC1'
        if fmt == 16:
            _need(pay, w * h)
            g = untile(np.frombuffer(pay[:w * h], np.uint8).reshape(-1, 1), w, h)[:, :, 0]
            return np.dstack([np.full_like(g, 255), np.full_like(g, 255), np.full_like(g, 255), g]), 'A8mask'
        if fmt == 14:
            _need(pay, w * h // 2)
            raw = np.frombuffer(pay[:w * h // 2], np.uint8)
            px = np.empty(w * h, np.uint8)
            px[0::2] = raw & 15; px[1::2] = raw >> 4
            g = untile(px.reshape(-1, 1), w, h)[:, :, 0] * 17
            return np.dstack([np.full_like(g, 255), np.full_like(g, 255), np.full_like(g, 255), g]).astype(np.uint8), 'A4mask'
    except Exception as ex:
        return None, 'err fmt %d: %s' % (fmt, ex)
    return None, 'unsupported fmt %d' % fmt


def decode_icn(b):
    if len(b) == 14016 and b[:4] == b'SMDH':      # SMDH wrapper (GO_jpn.icn / BB_jpn.icn): show the 48x48 large icon
        b = b[0x24C0:0x24C0 + 4608]
    if len(b) != 4608:
        return None, 'icn size %d' % len(b)
    v = np.frombuffer(b, '<u2').astype(np.uint32).reshape(-1, 1)
    a = untile(v, 48, 48)[:, :, 0]
    r = ((a >> 11) & 31) * 255 // 31; g = ((a >> 5) & 63) * 255 // 63; bl = (a & 31) * 255 // 31
    return np.dstack([r, g, bl, np.full(a.shape, 255)]).astype(np.uint8), 'RGB565'
