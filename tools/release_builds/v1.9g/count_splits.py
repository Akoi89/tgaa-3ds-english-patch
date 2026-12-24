# -*- coding: utf-8 -*-
"""Independent count for issue #3: every page WE created (no <E800 n> before its
first visible character) and the colour/mode state the page before it ends in.

State at the end of page A = the last colour/mode tag after A's last <E041>:
<E007> thought (blue), <E008> testimony, <E006> red emphasis, <E005>/<E014> other.
Page B is LOST when A ends in E006/E007/E008 and B restates none of them before
its first visible character. Read-only.

    python count_splits.py <tree> [<tree> ...]
"""
import collections, glob, os, re, sys
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/dlc_icons/tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8')
from dgs2tool.gmd import parse_gmd_bytes

TAG = re.compile(r'<[^>]*>')
COLOUR = re.compile(r'<(E005|E006|E007|E008|E014)>')
E041 = re.compile(r'<E041 [^>]*>')


def first_visible(p):
    s = TAG.sub('', p)
    return s.strip() != ''


def head(p):
    """Tags before the first visible character."""
    out, i = '', 0
    for m in re.finditer(r'<[^>]*>|[^<]', p):
        t = m.group(0)
        if t.startswith('<'):
            out += t
        elif t.strip():
            break
    return out


def end_state(p):
    ms = list(E041.finditer(p))
    tail = p[ms[-1].end():] if ms else p
    cs = COLOUR.findall(tail)
    return cs[-1] if cs else None


if __name__ != "__main__":
    pass
else:
  for tree in sys.argv[1:]:
    rows, splits = [], 0
    for f in sorted(glob.glob(os.path.join(tree, '**', '*.gmd'), recursive=True)):
        g = parse_gmd_bytes(open(f, 'rb').read())
        for e in g['entries']:
            pages = e['text'].split('<PAGE>')
            for i in range(1, len(pages)):
                b = pages[i]
                if not first_visible(b):
                    continue
                h = head(b)
                if '<E800' in h or not E041.search(h):
                    continue
                splits += 1
                st = end_state(pages[i - 1])
                if st in ('E006', 'E007', 'E008') and not COLOUR.search(h):
                    vis = TAG.sub('', b).replace('\r\n', ' ').strip()
                    rows.append((st, os.path.relpath(f, tree), e['label'], i, vis[:90]))
    c = collections.Counter(r[0] for r in rows)
    print('%s: our-split pages %d, lost %d %s' % (tree, splits, len(rows), dict(c)))
    for r in rows:
        print('  %s\t%s\t%s\tp%d\t%s' % r)
