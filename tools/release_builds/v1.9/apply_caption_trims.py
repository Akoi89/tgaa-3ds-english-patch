# -*- coding: utf-8 -*-
"""Apply the agreed wording trims to the last five five-line captions.

    python txtcut_fix\\apply_caption_trims.py            # dry run
    python txtcut_fix\\apply_caption_trims.py --write    # msg_cmn_jpn.fixed_final.arc

Unlike the other two scripts in here, this one DOES change words, so it refuses to
guess. Edit TRIMS below with the approved wording, or it does nothing.
Each entry is the full replacement caption as one string; the script re-breaks it
to four lines itself at 232 px and balances the result, exactly as the no-reword
pass did, so line breaks stay consistent across the whole widget.

Source is msg_cmn_jpn.fixed_with_captions.arc, i.e. this stacks on top of the
txtcut fix and the seven captions that needed no rewording.

WHY THESE FIVE ARE DIFFERENT: they are Capcom's own Chronicles wording, verified
against the whole corpus through the .arc files. The justification for touching
them at all is that the 3DS panel is four lines and Capcom wrote to a larger one,
which is the same reason 164 captions were already rewritten in this project.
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
SRC = os.path.join(HERE, 'msg_cmn_jpn.fixed_with_captions.arc')
DST = os.path.join(HERE, 'msg_cmn_jpn.fixed_final.arc')
ADV = pxwidth.advances(os.path.join(ROOT, 'testimony_pipeline', '_probe', '_tgaa1_base_font00.gfd'))
TAG = re.compile(r'<[^>]*>')
LIMIT = 232
MAX_LINES = 4
EOL = '\r\n'

#
# These are REPLACEMENTS, not whole captions, and deliberately so: retyping a caption risks
# silently swapping a quote glyph or a dash for a lookalike. Our text uses straight quotes in
# 'Rasu-tei' where Capcom's uses curly ones, and that is exactly the kind of difference a
# retype would destroy. Each pair must match exactly once in the entry or the script stops.
TRIMS = {
    'cast301_00_c': [('an antiques shop situated on a street corner',
                      'an antiques shop on a street corner')],
    'cast030_01_c': [('A judicial assistant who was travelling with Kazuma',
                      'A judicial assistant travelling with Kazuma'),
                     ('She is the epitome', "She's the epitome")],
    'cast030_02_c': [('a huge help to me always.', 'a huge help to me.')],
    'cast030_04_c': [('a huge help to me always.', 'a huge help to me.')],
    'cast060_02_c': [('Further details about the man are not forthcoming.',
                      'Further details about him are not forthcoming.')],
}


def px(s):
    return pxwidth.px(s, ADV)


def wrap(body, limit):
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
    n = len(wrap(body, LIMIT))
    lo, hi = max(px(w) for w in body.split()), LIMIT
    while lo < hi:
        mid = (lo + hi) // 2
        if len(wrap(body, mid)) <= n:
            hi = mid
        else:
            lo = mid + 1
    return wrap(body, lo)


def main():
    if not TRIMS:
        raise SystemExit('TRIMS is empty. Nothing agreed yet, so nothing to apply.')
    write = '--write' in sys.argv
    arcb = open(SRC, 'rb').read()
    archive = parse_arc(arcb)
    assert build_arc_bytes(archive) == arcb, 'arc does not round-trip; refusing'

    replacements, seen = {}, set()
    for e in archive['entries']:
        if not e.name.endswith('cast_caption_jpn.gmd'):
            continue
        g = parse_gmd_bytes(e.data)
        assert build_gmd_bytes(g) == e.data, 'gmd does not round-trip'
        for ent in g['entries']:
            lbl = ent.get('label')
            if lbl not in TRIMS:
                continue
            seen.add(lbl)
            before = [r.rstrip() for r in TAG.sub('', ent['text']).replace('\r', '').split('\n') if r.strip()]
            body = ' '.join(before)
            for old, new in TRIMS[lbl]:
                n = body.count(old)
                if n != 1:
                    raise SystemExit('%s: %r matches %d times, expected exactly 1.\n  text: %r'
                                     % (lbl, old, n, body))
                body = body.replace(old, new)
            rows = balanced(body)
            if len(rows) > MAX_LINES:
                raise SystemExit('%s still needs %d lines at %d px: %r'
                                 % (lbl, len(rows), LIMIT, TRIMS[lbl]))
            ent['text'] = EOL.join(rows)
            print('%-16s %d -> %d lines, widest %d px' % (lbl, len(before), len(rows), max(px(r) for r in rows)))
            for r in rows:
                print('      %4d %r' % (px(r), r))
        replacements[e.name] = build_gmd_bytes(g)

    missing = set(TRIMS) - seen
    if missing:
        raise SystemExit('these labels were not found in the archive: %s' % ', '.join(sorted(missing)))

    new_arc = build_arc_bytes(archive, replacements)
    check = parse_arc(new_arc)
    old = {e.name: e.data for e in archive['entries']}
    for e in check['entries']:
        if e.data != old[e.name]:
            assert e.name in replacements, 'unexpected change in %s' % e.name

    # nothing anywhere may still be five lines
    left = 0
    for e in check['entries']:
        if not e.name.endswith('cast_caption_jpn.gmd'):
            continue
        for ent in parse_gmd_bytes(e.data)['entries']:
            t = ent.get('text')
            if t and len([r for r in TAG.sub('', t).replace('\r', '').split('\n') if r.strip()]) > MAX_LINES:
                left += 1
    print('\ncaptions still over %d lines: %d' % (MAX_LINES, left))
    if left:
        raise SystemExit('REFUSING: %d captions are still too long' % left)

    if write:
        import hashlib
        open(DST, 'wb').write(new_arc)
        print('wrote %s  sha256 %s' % (DST, hashlib.sha256(new_arc).hexdigest()))
    else:
        print('dry run, nothing written.')


if __name__ == '__main__':
    main()
