# -*- coding: utf-8 -*-
"""Corpus loader for the bubble audit: every gmd in each of the four trees,
loose or inside an .arc, with the game's own font00 advances.

TREES are read-only shipped v1.9d state (updates) and fresh extracts of the
v1.9c DLC CIAs (extract_dlc.py). Nothing here writes into them.
"""
import glob
import os
import re
import sys

sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
from dgs2tool.arc import parse_arc            # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes      # noqa: E402
import pxwidth                                # noqa: E402

HERE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_bubble')
TREES = {
    'TGAA1': (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-base-3.3.6-dance\tree'),
    'TGAA2': (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-base-1.0.20-dance\tree'),
    'TGAA1_DLC': os.path.join(HERE, 'src', 'TGAA1_DLC'),
    'TGAA2_DLC': os.path.join(HERE, 'src', 'TGAA2_DLC'),
}
# Which font00 each tree draws with. The DLCs load the base game's font unless
# they ship their own (TGAA2's DLC does: c02/font/font00_jpn.gfd).
FONT_ARC = {
    'TGAA1': os.path.join(TREES['TGAA1'], 'archive', 'UI_cmn_jpn.arc'),
    'TGAA2': os.path.join(TREES['TGAA2'], 'archive', 'UI_cmn_jpn.arc'),
}
TAG = re.compile(r'<[^>]*>')
RUBY = re.compile(r'<RUBY>\s*<RB>(.*?)</RB>\s*<RT>.*?</RT>\s*</RUBY>', re.S)

_adv = {}


def advances(game):
    """game in TREES. TGAA1_DLC uses TGAA1's font; TGAA2_DLC ships its own."""
    if game in _adv:
        return _adv[game]
    os.makedirs(os.path.join(HERE, 'tmp'), exist_ok=True)
    if game == 'TGAA2_DLC':
        gfd = os.path.join(TREES['TGAA2_DLC'], 'c02', 'font', 'font00_jpn.gfd')
    else:
        base = 'TGAA1' if game.startswith('TGAA1') else 'TGAA2'
        gfd = pxwidth.font_from_arc(FONT_ARC[base], os.path.join(HERE, 'tmp', base + '_font00.gfd'))
    _adv[game] = pxwidth.advances(gfd)
    return _adv[game]


def px(line, adv):
    """Width in px of the DRAWN characters of one line (tags removed, ruby folded)."""
    vis = TAG.sub('', RUBY.sub(lambda m: m.group(1), line))
    return sum(adv.get(ord(c), 0) for c in vis)


def _norm(p, root):
    return os.path.relpath(p, root).replace(os.sep, '/')


def is_gmd(b):
    return b[:4] in (b'GMD\0', b'\0DMG')


def walk(game):
    """Yield (key, blob, doc) for every gmd; key = rel path or 'arc::member'."""
    root = TREES[game]
    for p in sorted(glob.glob(os.path.join(root, '**', '*.gmd'), recursive=True)):
        b = open(p, 'rb').read()
        try:
            d = parse_gmd_bytes(b)
        except Exception:
            continue
        yield _norm(p, root), b, d
    for p in sorted(glob.glob(os.path.join(root, '**', '*.arc'), recursive=True)):
        try:
            a = parse_arc(open(p, 'rb').read())
        except Exception:
            continue
        for e in a['entries']:
            if not is_gmd(e.data):
                continue
            try:
                d = parse_gmd_bytes(e.data)
            except Exception:
                continue
            yield '%s::%s' % (_norm(p, root), e.name), e.data, d


def entries(game):
    """Yield (key, label, text)."""
    for key, _b, d in walk(game):
        for i, e in enumerate(d['entries']):
            t = e.get('text')
            if t is None:
                continue
            yield key, (e['label'] or '#%d' % i), t


if __name__ == '__main__':
    for g in TREES:
        n = f = 0
        for key, b, d in walk(g):
            f += 1
            n += len(d['entries'])
        print('%-10s %4d gmd  %6d entries  font glyphs %d' % (g, f, n, len(advances(g))))
