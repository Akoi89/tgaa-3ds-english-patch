# -*- coding: utf-8 -*-
"""Restore Capcom's own line breaks inside <FONT 5> (the Jezail cursive) spans.

    python testimony_pipeline/restore_font_breaks.py            # dry run
    python testimony_pipeline/restore_font_breaks.py --apply

THE DEFECT. `font_jezail_jpn.gfd` is a decorative fixed-width font: 26 glyphs
(space ! ? U+2025, A-G, a-o), every advance 16 units, against font00's
proportional metrics. The strings drawn in it are pseudo-text, byte-identical to
Capcom's -- that alphabet is the design, not a truncated font, so nothing here is
translatable.

Our re-wrap joined lines Capcom had split. Measured against the cursive's OWN
metrics, against a ~345 unit box:

    ours    496 / 528 / 496 units on one line
    Capcom  224+256 / 240+272 / 224+256 across two

That is the "Jezaille Brett's cursive runs off the page" report on issue #1, and
it was invisible to every gate because the pipeline measures against font00.

THE FIX. Copy Capcom's <FONT 5> span verbatim over ours. The visible characters
are already identical; only the break placement (and where <E003 6> /
<E145 160 82> sit relative to it) differs. Nothing is reworded, nothing invented.
"""
import argparse, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes
import pxwidth

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OURS = os.path.join(ROOT, 'dlc_story_audit', 'tgaa2', 'dlc', 'idx2_105_dir', 'script')
JP = os.path.join(ROOT, 'dlc_story_audit', 'tgaa2', 'dlc', 'jp_idx2_dir', 'script')
SPAN = re.compile(r'<FONT 5>.*?</FONT>', re.S)
FILES = ['_sce08_c003_0010_jpn.gmd']


def spans(path):
    out = []
    for e in parse_gmd_bytes(open(path, 'rb').read())['entries']:
        for m in SPAN.finditer(e['text']):
            out.append((e['label'], m.group(0)))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    for name in FILES:
        ours, jp = os.path.join(OURS, name), os.path.join(JP, name)
        a, b = spans(ours), spans(jp)
        assert len(a) == len(b), 'span count differs: %d vs %d' % (len(a), len(b))
        for (la, _), (lb, _) in zip(a, b):
            assert la == lb, 'span order differs: %s vs %s' % (la, lb)
        # compare the visible CHARACTERS only, ignoring whitespace -- ours has a
        # space exactly where Capcom has the break, which is the defect being fixed.
        strip = lambda s: re.sub(r'\s+', '', re.sub(r'<[^<>]*>', '', s))
        for (_, sa), (_, sb) in zip(a, b):
            assert strip(sa) == strip(sb), 'visible text differs -- refusing:\n %r\n %r' % (sa, sb)

        g = parse_gmd_bytes(open(ours, 'rb').read())
        it = iter(s for _, s in b)
        n = 0
        for e in g['entries']:
            def sub(m):
                nonlocal n
                n += 1
                return next(it)
            e['text'] = SPAN.sub(sub, e['text'])
        print('%s: %d cursive spans restored to Capcom\'s layout' % (name, n))
        if args.apply:
            open(ours, 'wb').write(build_gmd_bytes(g))

    adv = pxwidth.advances(os.path.join(os.path.dirname(OURS), 'font', 'font_jezail_jpn.gfd'))
    TAG = re.compile(r'<[^<>]*>')
    worst = 0
    for name in FILES:
        for _, s in spans(os.path.join(OURS, name)):
            for line in re.split('\r\n|\n', TAG.sub('', s)):
                if line.strip():
                    worst = max(worst, pxwidth.px(line.strip(), adv))
    print('widest cursive line now: %d units (box ~345)' % worst)
    if not args.apply:
        print('\n(dry run -- nothing written; pass --apply)')


if __name__ == '__main__':
    main()
