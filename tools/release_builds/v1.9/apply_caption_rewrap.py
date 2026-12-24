# -*- coding: utf-8 -*-
"""Re-wrap the five-line TGAA1 cast captions that reach four lines without rewording.

    python txtcut_fix\\apply_caption_rewrap.py            # dry run
    python txtcut_fix\\apply_caption_rewrap.py --write    # msg_cmn_jpn.fixed_with_captions.arc

DELIBERATELY SEPARATE FROM THE txtcut FIX. The txtcut widths are measured; the
four-line caption ceiling is INFERRED, from 41 of 61 captions sitting at exactly
four lines, none at six, and one TGAA2 DLC caption condensed 5->4 for the same
reason (DETAILS.md:277). Keep the two fixes apart so a rig capture can confirm or
kill this one without touching the other.

The panel shrinks its type rather than clipping (DETAILS.md:35 and :264), so the
defect is "drawn small and soft", not cut off, and the fix is to reach four lines.

WIDTH: 232 px, which is the widest line the shipped three-line captions already
use. Nothing here invents a number and no word is changed -- only where the lines
break. The five captions that cannot reach four lines by wrapping are LEFT ALONE;
they need shortening, which is a wording change.
"""
import os
import re
import sys

ROOT = os.environ.get('TGAA_ROOT', os.environ['TGAA_ROOT'])
sys.path.insert(0, os.path.join(ROOT, 'testimony_pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'dlc_icons', 'tgaa2-en-patch'))

import pxwidth                                                    # noqa: E402
from dgs2tool.arc import parse_arc, build_arc_bytes               # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes         # noqa: E402

HERE = os.path.join(ROOT, 'txtcut_fix')
SRC = os.path.join(HERE, 'msg_cmn_jpn.fixed.arc')          # builds on the txtcut fix
DST = os.path.join(HERE, 'msg_cmn_jpn.fixed_with_captions.arc')
ADV = pxwidth.advances(os.path.join(ROOT, 'testimony_pipeline', '_probe', '_tgaa1_base_font00.gfd'))
TAG = re.compile(r'<[^>]*>')
LIMIT = int(os.environ.get('CAP_LIMIT', '232'))
MAX_LINES = 4
EOL = '\r\n'


def px(s):
    return pxwidth.px(s, ADV)


def greedy(body, limit):
    out, cur = [], ''
    for w in body.split():
        t = (cur + ' ' + w) if cur else w
        if px(t) <= limit or not cur:
            cur = t
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def balanced(body):
    """Same line count as greedy at LIMIT, but as even as possible."""
    n = len(greedy(body, LIMIT))
    lo = max((px(w) for w in body.split()), default=0)
    hi = LIMIT
    while lo < hi:
        mid = (lo + hi) // 2
        if len(greedy(body, mid)) <= n:
            hi = mid
        else:
            lo = mid + 1
    return greedy(body, lo)


def main():
    write = '--write' in sys.argv
    arcb = open(SRC, 'rb').read()
    archive = parse_arc(arcb)
    assert build_arc_bytes(archive) == arcb, 'arc does not round-trip; refusing'

    replacements, fixed, left = {}, [], []
    for e in archive['entries']:
        if not e.name.endswith('cast_caption_jpn.gmd'):
            continue
        g = parse_gmd_bytes(e.data)
        assert build_gmd_bytes(g) == e.data, 'gmd does not round-trip'
        changed = False
        for ent in g['entries']:
            text = ent.get('text')
            if text is None or not text.strip():
                continue
            rows = [r.rstrip() for r in TAG.sub('', text).replace('\r', '').split('\n') if r.strip()]
            if len(rows) <= MAX_LINES:
                continue
            body = ' '.join(rows)
            if len(greedy(body, LIMIT)) > MAX_LINES:
                left.append((ent['label'], len(rows)))
                continue
            new = balanced(body)
            assert ' '.join(new).split() == body.split(), 'words changed in %s' % ent['label']
            ent['text'] = EOL.join(new)
            fixed.append((ent['label'], len(rows), len(new), max(px(x) for x in new)))
            changed = True
        if changed:
            replacements[e.name] = build_gmd_bytes(g)

    print('caption re-wrap at %d px, ceiling %d lines\n' % (LIMIT, MAX_LINES))
    print('FIXED BY RE-WRAPPING (no word changed):')
    for lbl, a, b, w in fixed:
        print('  %-16s %d -> %d lines, widest %d px' % (lbl, a, b, w))
    print('\nLEFT ALONE, these need shortening and that is a wording decision:')
    for lbl, n in left:
        print('  %-16s %d lines' % (lbl, n))
    print('\n%d fixed, %d left' % (len(fixed), len(left)))

    new_arc = build_arc_bytes(archive, replacements)
    check = parse_arc(new_arc)
    old = {e.name: e.data for e in archive['entries']}
    for e in check['entries']:
        if e.data != old[e.name]:
            assert e.name in replacements, 'unexpected change in %s' % e.name
    print('arc %d -> %d bytes, %d member(s) changed' % (len(arcb), len(new_arc), len(replacements)))

    if write:
        import hashlib
        open(DST, 'wb').write(new_arc)
        print('\nwrote %s  sha256 %s' % (DST, hashlib.sha256(new_arc).hexdigest()))
    else:
        print('\ndry run, nothing written.')


if __name__ == '__main__':
    main()
