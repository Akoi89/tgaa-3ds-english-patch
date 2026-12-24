# -*- coding: utf-8 -*-
"""Re-wrap the 16 over-wide txtcut pages, merging ONLY rows that were wrapped.

A row was WRAPPED (its break is arbitrary, safe to move) if it could not have
held the first word of the row below it at the width the author was working to.
A row that had room for that word and broke anyway was broken ON PURPOSE -- a
diary timestamp, an "Age: 54" key/value, a bullet -- and its break is kept.

Author's working width per entry = the widest drawn row in that entry.
Right-align padding rows are re-padded, never wrapped or merged.
"""
import io, json, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
ROOT = os.environ.get('TGAA_ROOT', os.environ['TGAA_ROOT'])
sys.path.insert(0, os.path.join(ROOT, 'testimony_pipeline'))
import pxwidth
HERE = os.path.dirname(os.path.abspath(__file__))
ADV = pxwidth.advances(os.path.join(ROOT, 'testimony_pipeline', '_probe', '_tgaa1_base_font00.gfd'))
PAD_LEAD = 12
LIMIT = int(os.environ.get('LIMIT', '365'))
def px(s): return pxwidth.px(s, ADV)

def lead_of(s): return len(s) - len(s.lstrip())

def groups(rows, oldmax):
    """Rows -> list of (kind, lead, body, orig_rows, first_line)."""
    out = []
    for r in rows:
        t, ld = r['text'], lead_of(r['text'])
        if ld > PAD_LEAD:
            out.append(['pad', ld, t.strip(), 1, r['line']]); continue
        if out and out[-1][0] == 'flow' and out[-1][1] == ld and out[-1][4] + out[-1][3] == r['line']:
            prev = ' ' * ld + out[-1][2]
            first = t.strip().split()[0]
            if px(prev + ' ' + first) > oldmax:          # previous row was FULL -> it was wrapped
                out[-1][2] += ' ' + t.strip(); out[-1][3] += 1; continue
        out.append(['flow', ld, t.strip(), 1, r['line']])
    return out

def render(g, limit):
    kind, ld, body, _, _ = g
    if kind == 'pad':
        pad = 0
        while px(' ' * (pad + 1) + body) <= limit: pad += 1
        return [' ' * pad + body]
    prefix, out, cur = ' ' * ld, [], ''
    for w in body.split():
        t = (cur + ' ' + w) if cur else w
        if px(prefix + t) <= limit or not cur: cur = t
        else: out.append(prefix + cur); cur = w
    if cur: out.append(prefix + cur)
    return out

d = json.load(open(os.path.join(HERE, 'txtcut_shipped.json'), encoding='utf-8'))
bad = {(r['member'], r['label']) for r in d['over']}
by = {}
for r in d['all']: by.setdefault((r['member'], r['label']), []).append(r)
BUDGET = max(max(r['line'] for r in rows) for rows in by.values()) + 1

print('PROPOSED REWRAP, LIMIT %d px, ROW BUDGET %d\n' % (LIMIT, BUDGET))
merged_any, fails = [], []
for k in sorted(bad):
    rows = sorted(by[k], key=lambda r: r['line'])
    used = max(r['line'] for r in rows) + 1
    blanks = used - len(rows)
    oldmax = max(r['px'] for r in rows)
    gs = groups(rows, oldmax)
    new = [ln for g in gs for ln in render(g, LIMIT)]
    tot = len(new) + blanks
    ok = tot <= BUDGET
    if not ok: fails.append(k[1])
    nmerge = sum(g[3] - 1 for g in gs)
    if nmerge: merged_any.append(k[1])
    print('=== %-22s rows %d -> %d  (budget %d)  %s   %d merge(s)'
          % (k[1], used, tot, BUDGET, 'FITS' if ok else 'OVER BUDGET', nmerge))
    for ln in new:
        w = px(ln)
        print('   %4d %s%r' % (w, '!' if w > LIMIT else ' ', ln))
    print('')
print('SUMMARY: %d/%d fit at %d px. over budget: %s'
      % (len(bad) - len(fails), len(bad), LIMIT, ', '.join(fails) or 'none'))
