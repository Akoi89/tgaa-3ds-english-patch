# -*- coding: utf-8 -*-
"""Width helpers for SPEC_A_text. Three routes to glyph advances, all from the shipped-CIA extraction in ../_trees (read-only).
A: the audit's meas.py (meas.adv), its scratch gfd redirected into build_text so nothing is written outside it.
B: pxwidth.advances on a font00 gfd this module extracts itself from <tree>/c0/archive/UI_cmn_jpn.arc.
C: an independent reader written here: locates the glyph table by scanning for the ascending code run 0x20,0x21,...
   (no use of the header layout), reads the low 12 bits of the dword at +12 of each record.
"""
import os
import struct
import sys

BT = (os.environ['TGAA_ROOT'] + r'/_gaps/issue1_20261007/build_text/')
AUD = (os.environ['TGAA_ROOT'] + r'/_gaps/issue1_20261007')
TREES = AUD + '/_trees/'
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/dlc_icons/tgaa2-en-patch'))
sys.path.insert(0, AUD)
import meas  # noqa: E402
meas.H = BT + '_routeA_'          # meas.adv writes its temp gfd to H + '_font_...'; keep it inside build_text
import pxwidth  # noqa: E402
from dgs2tool.arc import parse_arc  # noqa: E402

GAME_TREE = {'T1': 'T1base', 'T2': 'T2base'}
_B = {}
_C = {}


def font_bytes(tree, fontname='font00'):
    a = parse_arc(open(TREES + tree + '/c0/archive/UI_cmn_jpn.arc', 'rb').read())
    hits = [e for e in a['entries'] if e.name.endswith(fontname + '_jpn.gfd')]
    assert len(hits) == 1, [e.name for e in a['entries'] if e.name.endswith('.gfd')]
    return hits[0].data


def adv_A(tree):
    return meas.adv(tree)


def adv_B(tree):
    if tree not in _B:
        p = BT + '_routeB_%s_font00.gfd' % tree
        open(p, 'wb').write(font_bytes(tree))
        _B[tree] = pxwidth.advances(p)
    return _B[tree]


def adv_C(tree):
    if tree in _C:
        return _C[tree]
    b = font_bytes(tree)
    found = None
    for stride in (20, 16, 24, 12):
        for p in range(0, len(b) - 4 * stride):      # byte steps: the table is not dword-aligned
            if all(struct.unpack_from('<I', b, p + k * stride)[0] == 0x20 + k for k in range(4)):
                found = (p, stride)
                break
        if found:
            break
    assert found, 'table not found'
    p, stride = found
    # walk back to the start of the ascending run, then forward to its end
    while p - stride >= 0 and struct.unpack_from('<I', b, p - stride)[0] < struct.unpack_from('<I', b, p)[0]:
        p -= stride
    out = {}
    prev = -1
    while p + stride <= len(b):
        code = struct.unpack_from('<I', b, p)[0]
        if code <= prev or code > 0x10FFFF:
            break
        out[code] = struct.unpack_from('<I', b, p + 12)[0] & 0xFFF
        prev = code
        p += stride
    _C[tree] = out
    return out


def px(s, a):
    return sum(a.get(ord(c), 0) for c in s)


def widths3(game, s):
    t = GAME_TREE[game]
    return px(s, adv_A(t)), px(s, adv_B(t)), px(s, adv_C(t))


def w(game, s):
    a, b, c = widths3(game, s)
    assert a == b == c, (game, s, a, b, c)
    return a


def missing(game, s):
    a = adv_A(GAME_TREE[game])
    return [c for c in s if ord(c) not in a]


def splits(game, words):
    """every 2-row split: (i, row1, row2, w1, w2)"""
    out = []
    for i in range(1, len(words)):
        r1, r2 = ' '.join(words[:i]), ' '.join(words[i:])
        out.append((i, r1, r2, w(game, r1), w(game, r2)))
    return out


def best_minmax(game, words):
    return min(splits(game, words), key=lambda x: (max(x[3], x[4]), x[0]))
