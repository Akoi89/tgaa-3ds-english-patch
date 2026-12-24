# -*- coding: utf-8 -*-
"""Shared rule + measurement for the location card (dtc_move_main.gui, top screen).

Layout (UI_cmn_jpn.arc::UI/1_ig/13_dtc/dtc_move_main.gui, identical in TGAA1 3.3.7,
TGAA2 1.0.21 and both Japanese originals, read with guiparse.py):
  m_text00_jpn  title        Font 4  FontSize 16  Size 160x20   centre-anchored at x=302
  m_text01_jpn  description  Font 0  FontSize 12  Size 156x100  top-left at x=228, LineSpace 7
  neither has AutoWrap or AutoScale; nothing in the file clips, the panel/screen edge does.

Measurement model (evidence in PLACECARD_AUDIT.md):
  description: font00 advances x 12/16 = 0.75 px per unit (font00 declared size 16)
  title:       font02 advances x 16/15.75 px per unit (font02 declared 15.75); font 4 = font02
               is the only font whose metrics agree with both photographs and the JP set.
Budgets are stated in FONT UNITS so they can be compared with other audits:
  TITLE_OK   = 170  widest Japanese title, proven whole on Capcom's own screen
  TITLE_CLIP = 191  'First-Class Passageway', photographed running past the panel edge
  DESC_OK    = 216  widest Japanese description line that does not end in punctuation
  DESC_CLIP  = 223  'member of the crew at all times.', photographed cut (if the report's
                    'every line' is exact); geometric estimate of the panel edge ~392 px
                    puts the limit at 218 units.
  DESC_LINES = 5    Capcom's maximum; box 100 px / (12 + 7) = 5 lines
"""
import os
import re
import sys

sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
import pxwidth  # noqa: E402
from dgs2tool.arc import parse_arc  # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes  # noqa: E402

HERE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_placecard')
SRC = os.path.join(HERE, 'src')
GAMES = ('TGAA1', 'TGAA2', 'TGAA1_DLC', 'TGAA2_DLC')
TAG = re.compile(r'<[^>]*>')

TITLE_OK, TITLE_CLIP = 170, 191
DESC_OK, DESC_CLIP, DESC_LINES = 216, 223, 5
DESC_SCALE = 12.0 / 16.0
TITLE_SCALE = 16.0 / 15.75
DESC_LEFT = 228.0
TITLE_CENTRE = 302.0

_fonts = {}


def fonts(game):
    """(font00 advances, font02 advances) of the base game the tree draws with."""
    base = 'TGAA1' if game.startswith('TGAA1') else 'TGAA2'
    if base in _fonts:
        return _fonts[base]
    arc = os.path.join(SRC, base, 'c00', 'archive', 'UI_cmn_jpn.arc')
    os.makedirs(os.path.join(HERE, 'tmp'), exist_ok=True)
    out = {}
    for e in parse_arc(open(arc, 'rb').read())['entries']:
        for f in ('font00', 'font02'):
            if e.name.endswith('/%s_jpn.gfd' % f):
                p = os.path.join(HERE, 'tmp', '%s_%s_jpn.gfd' % (base, f))
                open(p, 'wb').write(e.data)
                out[f] = pxwidth.advances(p)
    _fonts[base] = (out['font00'], out['font02'])
    return _fonts[base]


def vis(s):
    return TAG.sub('', s)


def units(line, adv):
    return sum(adv.get(ord(c), 0) for c in vis(line))


def lines_of(text):
    return [l for l in text.replace('\r\n', '\n').split('\n') if vis(l).strip()]


def explain_files(game):
    """(kind, path) for every explain_title/explain_content gmd in the tree, loose or in an arc."""
    root = os.path.join(SRC, game)
    found = []
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            if f in ('explain_title_jpn.gmd', 'explain_content_jpn.gmd'):
                found.append(('title' if 'title' in f else 'desc', os.path.join(dp, f)))
            elif f.endswith('.arc'):
                try:
                    a = parse_arc(open(os.path.join(dp, f), 'rb').read())
                except Exception:
                    continue
                for e in a['entries']:
                    if e.name.endswith(('explain_title_jpn.gmd', 'explain_content_jpn.gmd')):
                        found.append(('title' if 'title' in e.name else 'desc', os.path.join(dp, f) + '::' + e.name))
    return found


def load_gmd(path):
    if '::' in path:
        p, m = path.split('::', 1)
        for e in parse_arc(open(p, 'rb').read())['entries']:
            if e.name == m:
                return parse_gmd_bytes(e.data)
        raise SystemExit('no member ' + m)
    return parse_gmd_bytes(open(path, 'rb').read())


def measure(game, kind, text):
    """Per line: (units, px, right_edge_px, text)."""
    f00, f02 = fonts(game)
    out = []
    for l in lines_of(text):
        if kind == 'title':
            u = units(l, f02)
            px = u * TITLE_SCALE
            right = TITLE_CENTRE + px / 2.0
        else:
            u = units(l, f00)
            px = u * DESC_SCALE
            right = DESC_LEFT + px
        out.append((u, round(px, 1), round(right, 1), vis(l)))
    return out


def status(kind, u):
    if kind == 'title':
        return 'ok' if u <= TITLE_OK else ('clip' if u >= TITLE_CLIP else 'uncertain')
    return 'ok' if u <= DESC_OK else ('clip' if u >= DESC_CLIP else 'uncertain')
