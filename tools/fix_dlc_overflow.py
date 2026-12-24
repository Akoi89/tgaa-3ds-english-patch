# -*- coding: utf-8 -*-
"""Re-split TGAA2 DLC script lines that overflow the text box.

    python fix_dlc_overflow.py <dlc-romfs> <font00.gfd> [--apply]

Words are NEVER changed -- only the position of the line breaks inside a page.
Every tag stays glued to the word it followed. A page is rewritten only if the
re-split brings every one of its lines to <= LIMIT and the tag-stripped word
sequence is unchanged.

LIMIT=345 is MEASURED, not guessed (TGAA2-DLC-WIDTHPROBE, rig, 2026-09-03).

The probe planted rules `NNN.........|` of exact known width in the DLC dialogue box and
they were read off screen. What constrains the line is not the box edge but the
PAGE-ADVANCE ARROW:

    text origin      x = 377 px      scale 2.09-2.10 px per unit
    arrow left edge  x = 1100 px  -> (1100-377)/2.095 = 345 units
    box inner edge   x = 1141 px  -> ~365 units

Read off the captures: 280/300/310/320/330 clear the arrow; 350's terminal bar lands ON
the arrow; 360's runs past it to the box edge. So ~345 is the usable width, and 365 is
the absolute edge -- which is why the playtest's 366 and 368 clipped only marginally
while 379 and 390 clipped badly.

Three independent estimates agree: the tester's photograph gave ~342, this probe gives
344-346, and pxwidth.STATEMENT=345 was calibrated in-game on TGAA1 long before either.

Two DLC cross-examination lines sit at 338 and 342 -- inside the budget, and left ALONE.
This project has twice shipped a build that "fixed" clipping that was never happening.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.environ.get('DGS2TOOL', '.'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes   # noqa: E402
import pxwidth as P                                          # noqa: E402

LIMIT = 345
TOKEN = re.compile(r'<[^>]*>|[^\s<]+|\s+')

# Centring (rig-proven 2026-09-27, model_tests/_v19h_cntr_rig2): on a page with <CNTR> after its last <E041>, a
# line is centred only if it carries <CNTR> itself; a visible line without one falls back to the LEFT. The
# Japanese restates <E042><CNTR> at the start of every centred line. A re-wrap that moves a line break must do
# the same, or the words it pushes onto a new line render off-centre (v1.9h: 29 such lines shipped).
CENTRE = '<E042><CNTR>'
_VIS = re.compile(r'[^<>\s](?![^<]*>)')


def centre_new_lines(page):
    """Return `page` with <E042><CNTR> at the start of every line after the first (right after its CRLF,
    before any other tag) that has visible text and no <CNTR> of its own, when the page is centred.
    Lines that already carry a <CNTR> anywhere, the first line and non-centred pages are left as they are."""
    ms = list(re.finditer(r'<E041 [^>]*>', page))
    s0 = ms[-1].end() if ms else 0
    seg = page[s0:]
    if '<CNTR>' not in seg:
        return page
    lines = seg.split('\r\n')
    for k in range(1, len(lines)):
        if _VIS.search(lines[k]) and '<CNTR>' not in lines[k]:
            lines[k] = CENTRE + lines[k]
    return page[:s0] + '\r\n'.join(lines)


def centring_only_added(before, after):
    """Proof for centre_new_lines: the only change is <E042><CNTR> inserted at line starts. Returns the count."""
    a, b = before.split('\r\n'), after.split('\r\n')
    assert len(a) == len(b), 'line count changed'
    n = 0
    for x, y in zip(a, b):
        if x != y:
            assert y == CENTRE + x, (x, y)
            n += 1
    return n


def split_body(page):
    """page -> (prefix, body, suffix); body is the run of visible text lines."""
    m = re.match(r'^((?:<[^>]*>|[\r\n \t])*)', page)
    prefix = m.group(1)
    rest = page[len(prefix):]
    t = re.search(r'((?:<[^>]*>|[\r\n \t])*)$', rest)
    suffix = t.group(1)
    return prefix, rest[:len(rest) - len(suffix)], suffix


def words_of(body):
    """Words a line break may fall between. A tag glues to the word before it (as before), and visible text that
    follows with NO whitespace in between glues too: a tag between two non-space characters is not a word
    boundary (v1.9k). Before, Capcom's `polish<E005>.`, `meat...<E003>and` and `m-<E003 4>my` were split there
    and rewrap() rejoined the pieces with a space (`polish<E005> .`, `meat...<E003> and`, `m-<E003 4> my`)."""
    out = []
    gap = False                     # whitespace seen since the last visible token
    for x in TOKEN.findall(body.replace('\r\n', ' ')):
        if x.isspace():
            gap = True
            continue
        if out and (P.TAG.fullmatch(x) or not gap):
            out[-1] += x
        else:
            out.append(x)
        if not P.TAG.fullmatch(x):
            gap = False
    return out


def rewrap(words, adv, limit, nlines):
    """Greedy-balanced split into exactly nlines, minimising the widest line."""
    def widths(cuts):
        parts, prev = [], 0
        for c in list(cuts) + [len(words)]:
            parts.append(' '.join(words[prev:c])); prev = c
        return parts, max(P.px(P.TAG.sub('', p), adv) for p in parts)

    best = None
    if nlines == 2:
        for i in range(1, len(words)):
            parts, m = widths([i])
            if best is None or m < best[1]:
                best = (parts, m)
    elif nlines == 3:
        for i in range(1, len(words) - 1):
            for j in range(i + 1, len(words)):
                parts, m = widths([i, j])
                if best is None or m < best[1]:
                    best = (parts, m)
    return best


def main():
    root, gfd = sys.argv[1], sys.argv[2]
    apply = '--apply' in sys.argv
    files = sorted(glob.glob(os.path.join(root, 'script', '*.gmd')))
    if not files:
        raise SystemExit('no .gmd found under %s -- wrong path?' % os.path.join(root, 'script'))
    adv = P.advances(gfd)
    total = fixed = failed = 0

    for f in files:
        raw = open(f, 'rb').read()
        g = parse_gmd_bytes(raw)
        touched = False
        for e in g['entries']:
            txt = e['text'] or ''
            pages = txt.split('<PAGE>')
            for pi, page in enumerate(pages):
                lines = P.lines(page)
                if not lines or max(P.px(l, adv) for l in lines) <= LIMIT:
                    continue
                total += 1
                prefix, body, suffix = split_body(page)
                words = words_of(body)
                got = None
                for n in (len(lines), len(lines) + 1):
                    if n < 2 or n > 3 or len(words) < n:
                        continue
                    cand = rewrap(words, adv, LIMIT, n)
                    if cand and cand[1] <= LIMIT:
                        got = cand
                        break
                seq = P.TAG.sub('', body.replace('\r\n', ' ')).split()
                if got is None:
                    failed += 1
                    print('  UNFIXED %-26s %-22s p%-3d  %s'
                          % (os.path.basename(f)[:26], (e['label'] or '')[:22], pi, lines[0][:46]))
                    continue
                new_body = '\r\n'.join(got[0])
                if P.TAG.sub('', new_body.replace('\r\n', ' ')).split() != seq:
                    failed += 1
                    print('  WORDSEQ CHANGED, skipped: %s %s p%d' % (os.path.basename(f), e['label'], pi))
                    continue
                fixed += 1
                print('  %-26s %-22s p%-3d  %3d -> %3d  %d->%d lines'
                      % (os.path.basename(f).replace('_jpn.gmd', '')[:26], (e['label'] or '')[:22], pi,
                         max(P.px(l, adv) for l in lines), got[1], len(lines), len(got[0])))
                for l in got[0]:
                    print('        | %s' % P.TAG.sub('', l))
                plain = prefix + new_body + suffix
                pages[pi] = centre_new_lines(plain)
                centring_only_added(plain, pages[pi])
                touched = True
            if touched:
                e['text'] = '<PAGE>'.join(pages)
        if touched and apply:
            open(f, 'wb').write(build_gmd_bytes(g))

    print('\npages over %d: %d   re-split: %d   unfixed: %d%s'
          % (LIMIT, total, fixed, failed, '   (WRITTEN)' if apply else '   (dry run)'))


if __name__ == '__main__':
    main()
