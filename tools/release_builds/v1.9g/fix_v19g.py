# -*- coding: utf-8 -*-
"""v1.9g page-B state fix (issue #3). Reads a FRESH extraction of the shipped
v1.9f CIA, writes ONLY the changed gmds to <outdir>/<rel>.

  colour list rows: rel label pN - <E00x>
      insert <E00x> into page B's head right after the restated
      <E041 X Y> [<E042>|<CNTR>]* <E025 N> run (after <E041 ..> run if no E025)
  speed list rows : rel label pN old new
      page B's head must hold exactly one <E025 old>, in the layout run right
      after <E041>; it becomes <E025 new>

Every edit asserts the page is what the analysis saw. Round-trip check: the
gmd writer must reproduce every touched file byte for byte before editing.

    python fix_v19g.py <fresh_content0> <outdir> <speed.tsv> <colour.tsv>
"""
import collections, os, re, sys
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/dlc_icons/tgaa2-en-patch'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/_issue3'))
sys.stdout.reconfigure(encoding='utf-8')
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes
from count_splits import head, end_state, COLOUR

fresh, outdir, speed_tsv, colour_tsv = sys.argv[1:5]
RUN = re.compile(r'^(\r\n)?(<E041 \d+ \d+>)((?:<E042>|<CNTR>)*)(<E025 [0-9.]+>)?')


def rows(p):
    for line in open(p, encoding='utf-8'):
        c = line.rstrip('\n').split('\t')
        if len(c) == 5:
            yield c[0], c[1], int(c[2][1:]), c[3], c[4]


jobs = collections.defaultdict(list)
for r in rows(speed_tsv):
    jobs[r[0]].append(('speed',) + r[1:])
for r in rows(colour_tsv):
    jobs[r[0]].append(('colour',) + r[1:])

log = []
for rel in sorted(jobs):
    src = os.path.join(fresh, rel.replace('/', os.sep))
    raw = open(src, 'rb').read()
    g = parse_gmd_bytes(raw)
    assert build_gmd_bytes(g) == raw, 'gmd writer does not round-trip %s' % rel
    ents = {e['label']: e for e in g['entries']}
    assert len(ents) == len(g['entries']), 'duplicate labels in %s' % rel
    # speed first, then colour (colour inserts after the E025, so order-safe)
    for kind, label, p, old, new in sorted(jobs[rel], key=lambda j: j[0] != 'speed'):
        e = ents[label]
        pages = e['text'].split('<PAGE>')
        b = pages[p]
        h = head(b)
        assert '<E800' not in h and '<E041' in h, (rel, label, p, 'not a split page')
        m = RUN.match(b)
        assert m, (rel, label, p, 'page B does not open with the restated E041 run', b[:80])
        if kind == 'speed':
            sp = re.findall(r'<E025 [0-9.]+>', h)
            assert sp == ['<E025 %s>' % old], (rel, label, p, sp, old)
            assert m.group(4) == '<E025 %s>' % old, (rel, label, p, m.group(0))
            nb = b[:m.start(4)] + '<E025 %s>' % new + b[m.end(4):]
        else:
            assert not COLOUR.search(h), (rel, label, p, 'head already has a colour tag')
            st = end_state(pages[p - 1])
            assert '<%s>' % st == new, (rel, label, p, st, new)
            if new == '<E006>':
                # the red span must still close on page B
                cs = COLOUR.findall(b)
                assert cs and cs[0] == 'E005', (rel, label, p, 'red does not close on B', cs)
            at = m.end()
            nb = b[:at] + new + b[at:]
        pages[p] = nb
        e['text'] = '<PAGE>'.join(pages)
        log.append('%s\t%s\t%s\tp%d\t%r -> %r' % (kind, rel, label, p, b[:m.end() + 12], nb[:m.end() + 12 + len(nb) - len(b)]))
    out = os.path.join(outdir, rel.replace('/', os.sep))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'wb').write(build_gmd_bytes(g))

for l in log:
    print(l)
c = collections.Counter(l.split('\t')[0] for l in log)
print('## edits %s, gmds written %d' % (dict(c), len(jobs)))
