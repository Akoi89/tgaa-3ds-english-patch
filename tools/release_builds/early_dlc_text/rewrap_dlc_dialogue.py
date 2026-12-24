# -*- coding: utf-8 -*-
"""Re-wrap the TGAA2 DLC's conversation text to the MEASURED box width.

    python rewrap_dlc_dialogue.py <dlc-romfs> <font00.gfd> [--apply] [--diff FILE]

WHY. The DLC is wrapped at about 265 units in a box measured on the rig at 345 (see
`make_width_probe.py` for the measurement). The median line is 190, so roughly half the box
goes unused, which shows on hardware as uneven margins, with sentences
breaking across pages for no reason.

TARGET IS 340, NOT 345. 345 is where text meets the page-advance arrow; a layout budget
belongs below its hard limit. 340 leaves 5 units of clearance -- about 10.5 px at the
measured 2.095 px/unit -- and recovers 37 more page collapses than 335 did (339 vs 302).

SCOPE, deliberately narrow:
  * ONLY `dialogue`-class pages -- ordinary E041 conversation, which is what was complained
    about. `widget` (narration, Court Record notices) and `hand` (CNTR/SIZE/ruby) pages are
    left alone.
  * Cross-examination statements are EXCLUDED: they are a different widget with their own
    in-game calibration of 345, and narrowing them to 340 would be churn, not a fix.
  * NO `<PAGE>` marker is added or removed. Page count is identical before and after.
    Reducing page count needs MERGING, which is a separate operation capped at 72 pages by
    the `<E800>` rule -- reviewed 2026-09-03 and deliberately NOT done.

SAFETY. Words are never changed and tags never move relative to the word they follow; both
are asserted before anything is written. A page is re-wrapped ONLY when doing so removes a
line; see the comment in main() for the measurement behind that rule.
"""
import glob
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes      # noqa: E402
import pxwidth as P                                             # noqa: E402
from fix_dlc_overflow import split_body, words_of               # noqa: E402

TARGET = 340


def greedy(words, adv, limit):
    lines, cur = [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if not cur or P.px(P.TAG.sub('', t), adv) <= limit:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def main():
    root, gfd = sys.argv[1], sys.argv[2]
    apply = '--apply' in sys.argv
    diff_path = None
    if '--diff' in sys.argv:
        diff_path = sys.argv[sys.argv.index('--diff') + 1]
    adv = P.advances(gfd)

    out = io.StringIO()
    pages_seen = changed = lines_before = lines_after = 0

    for f in sorted(glob.glob(os.path.join(root, 'script', '*.gmd'))):
        g = parse_gmd_bytes(open(f, 'rb').read())
        touched = False
        for e in g['entries']:
            txt = e['text'] or ''
            if not txt.strip():
                continue
            pages = txt.split('<PAGE>')
            is_stmt = P.is_statement(txt)
            for pi, page in enumerate(pages):
                old_lines = P.lines(page)
                if len(old_lines) < 1:
                    continue
                if P.hand_laid_out(page) or is_stmt:
                    continue
                if not (P.is_standard_dialogue_segment(page)
                        or P.is_interactive_tutorial_segment(page)):
                    continue
                pages_seen += 1
                prefix, body, suffix = split_body(page)
                words = words_of(body)
                if not words:
                    continue
                new = greedy(words, adv, TARGET)
                # ONLY re-wrap when it actually REMOVES a line. Re-wrapping a page that
                # still needs the same number of lines saves nothing and makes the text
                # ragged: measured on this script, plain greedy left 400 pages ending in a
                # line under 100 units where there are currently ZERO, and 889 of its 1191
                # rewraps saved no line at all. The complaint being fixed is uneven
                # margins, so churn that adds orphan lines is a regression, not a fix.
                # The pages that collapse two lines into one are the entire win.
                new_body = '\r\n'.join(new)
                if len(new) >= len(old_lines) or new_body == body:
                    lines_before += len(old_lines); lines_after += len(old_lines)
                    continue
                seq_a = P.TAG.sub('', body.replace('\r\n', ' ')).split()
                seq_b = P.TAG.sub('', new_body.replace('\r\n', ' ')).split()
                assert seq_a == seq_b, (f, e['label'], pi, 'words changed')
                assert sorted(P.TAG.findall(body)) == sorted(P.TAG.findall(new_body)), 'tags changed'
                widest = max(P.px(P.TAG.sub('', l), adv) for l in new)
                assert widest <= TARGET, (f, e['label'], pi, widest)

                changed += 1
                lines_before += len(old_lines); lines_after += len(new)
                out.write('%s  %s  page %d   %d -> %d lines\n'
                          % (os.path.basename(f).replace('_jpn.gmd', ''), e['label'], pi,
                             len(old_lines), len(new)))
                for l in old_lines:
                    out.write('   -  %-46s %3d\n' % (l, P.px(l, adv)))
                for l in new:
                    t = P.TAG.sub('', l)
                    out.write('   +  %-46s %3d\n' % (t, P.px(t, adv)))
                out.write('\n')
                pages[pi] = prefix + new_body + suffix
                touched = True
            if touched:
                e['text'] = '<PAGE>'.join(pages)
        if touched and apply:
            open(f, 'wb').write(build_gmd_bytes(g))

    print('dialogue pages considered : %d' % pages_seen)
    print('pages re-wrapped          : %d' % changed)
    print('visible lines %d -> %d   (%+d)' % (lines_before, lines_after, lines_after - lines_before))
    print('target %d units; statements, widget and hand-laid pages untouched' % TARGET)
    if diff_path:
        io.open(diff_path, 'w', encoding='utf-8').write(out.getvalue())
        print('diff -> %s' % diff_path)
    print('WRITTEN' if apply else 'dry run -- pass --apply to write')


if __name__ == '__main__':
    main()
