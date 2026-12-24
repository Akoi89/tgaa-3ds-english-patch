# -*- coding: utf-8 -*-
"""Apply hand-chosen line breaks from the 2026-09-03 review.

    python apply_review_breaks.py <dlc-romfs> <font00.gfd> [--apply]

`fix_dlc_overflow.py` picks the split that MINIMISES the widest line. That is the right
default, but it is blind to readability: it happily breaks "Prosecutor's / Office" and
"a qualified / lawyer". The review flagged both. These two overrides keep the phrase
together at a small cost in balance.

As everywhere else in this pipeline: words and tags are never changed, only the position
of the line breaks, and that is asserted before anything is written.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes      # noqa: E402
import pxwidth as P                                             # noqa: E402
from fix_dlc_overflow import (split_body, words_of, LIMIT,      # noqa: E402
                              centre_new_lines, centring_only_added)

# (file, label, page) -> word index of each line break
OVERRIDES = {
    # "Yumei University...and a qualified / lawyer" -> break after "...and".
    # This is also exactly where Capcom's Japanese breaks: 〜であり‥‥ / 《弁護士》の資格を持ち、
    ('_sce08_c000_0010_jpn.gmd', 'L_START_3', 23): [6, 8],
    # "the Prosecutor's / Office for amusement" -> keep "Prosecutor's Office" together.
    ('_sce09_c003_0030_jpn.gmd', 'L_TF_EVIDENCE_OK', 15): [5],
}


def main():
    root, gfd = sys.argv[1], sys.argv[2]
    apply = '--apply' in sys.argv
    adv = P.advances(gfd)

    for (fn, label, pi), cuts in OVERRIDES.items():
        path = os.path.join(root, 'script', fn)
        g = parse_gmd_bytes(open(path, 'rb').read())
        hit = False
        for e in g['entries']:
            if e['label'] != label:
                continue
            pages = (e['text'] or '').split('<PAGE>')
            prefix, body, suffix = split_body(pages[pi])
            words = words_of(body)
            parts, prev = [], 0
            for c in list(cuts) + [len(words)]:
                parts.append(' '.join(words[prev:c])); prev = c
            new_body = '\r\n'.join(parts)
            old_seq = P.TAG.sub('', body.replace('\r\n', ' ')).split()
            new_seq = P.TAG.sub('', new_body.replace('\r\n', ' ')).split()
            assert old_seq == new_seq, (fn, label, 'word sequence changed')
            assert sorted(P.TAG.findall(body)) == sorted(P.TAG.findall(new_body)), 'tags changed'
            widest = max(P.px(P.TAG.sub('', p), adv) for p in parts)
            assert widest <= LIMIT, (fn, label, widest)

            print('%s  %s  page %d   widest %d px' % (fn.replace('_jpn.gmd', ''), label, pi, widest))
            print('  before:')
            for l in P.lines(pages[pi]):
                print('     %-44s %3d px' % (l, P.px(l, adv)))
            print('  after:')
            for p in parts:
                t = P.TAG.sub('', p)
                print('     %-44s %3d px' % (t, P.px(t, adv)))
            print()
            # A moved break on a centred page must start its new line with a centring tag, or
            # the line falls back to the left (rig, 2026-09-27; this override caused one of the
            # 29 uncentred lines fixed in v1.9h).
            plain = prefix + new_body + suffix
            pages[pi] = centre_new_lines(plain)
            centring_only_added(plain, pages[pi])
            e['text'] = '<PAGE>'.join(pages)
            hit = True
        assert hit, ('label not found', fn, label)
        if apply:
            open(path, 'wb').write(build_gmd_bytes(g))

    print('WRITTEN' if apply else 'dry run -- pass --apply to write')


if __name__ == '__main__':
    main()
