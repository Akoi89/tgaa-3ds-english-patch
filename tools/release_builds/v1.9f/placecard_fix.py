# -*- coding: utf-8 -*-
"""Re-wrap every location-card description whose line is over DESC_OK units.

Rewrap only: \\r\\n moved, no word / punctuation / tag changed (tags stay glued to
their token). A description may use at most DESC_LINES lines (Capcom's maximum,
box 100 px / 19 px pitch). Balanced greedy: the wrap with the fewest lines whose
widest line is minimal. Entries that cannot be held in DESC_LINES lines of
DESC_OK units are NOT written; they are listed for a wording trim.

Titles are single-line and are not touched here (see PLACECARD_AUDIT.md).

Inputs : src/<game>/c00/msg/explain_content_jpn.gmd (shipped v1.9e trees)
Outputs: out/<game>/msg/explain_content_jpn.gmd, tmp/fix_log.json
"""
import json
import os
import re
import sys

import placecard as PC
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes

OUT = os.path.join(PC.HERE, 'out')
TOKEN = re.compile(r'(?:<[^>]*>|[^\s<])+')
BUDGET = PC.DESC_OK
MAXL = PC.DESC_LINES


def tokens(text):
    return TOKEN.findall(text)


def sig(text):
    return ' '.join(tokens(text))


def width(toks, adv):
    return PC.units(' '.join(toks), adv)


def wrap(toks, adv, budget, maxl):
    """Best wrap: fewest lines first, then the smallest widest line. DP over
    break positions; returns list of lines (token lists) or None."""
    n = len(toks)
    # cost[i] = (lines, maxwidth) for toks[i:]
    INF = (10 ** 6, 10 ** 6)
    best = [INF] * (n + 1)
    nxt = [None] * (n + 1)
    best[n] = (0, 0)
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n + 1):
            w = width(toks[i:j], adv)
            if w > budget:
                break
            l, m = best[j]
            if l >= 10 ** 6:
                continue
            cand = (l + 1, max(m, w))
            if cand < best[i]:
                best[i] = cand
                nxt[i] = j
    if best[0][0] > maxl:
        return None
    lines = []
    i = 0
    while i < n:
        lines.append(toks[i:nxt[i]])
        i = nxt[i]
    return lines


def main():
    f00_by = {}
    log = dict(rewrapped=[], unfixable=[], untouched=0)
    for game in ('TGAA1', 'TGAA2'):
        adv = PC.fonts(game)[0]
        src = os.path.join(PC.SRC, game, 'c00', 'msg', 'explain_content_jpn.gmd')
        raw = open(src, 'rb').read()
        doc = parse_gmd_bytes(raw)
        assert build_gmd_bytes(doc) == raw, 'null round-trip failed ' + src
        changed = False
        for e in doc['entries']:
            t = e.get('text')
            if t is None:
                continue
            lines = PC.lines_of(t)
            if all(PC.units(l, adv) <= BUDGET for l in lines) and len(lines) <= MAXL:
                log['untouched'] += 1
                continue
            toks = tokens(t)
            new = wrap(toks, adv, BUDGET, MAXL)
            if new is None:
                need = wrap(toks, adv, BUDGET, 12)
                log['unfixable'].append(dict(game=game, label=e['label'], lines_needed=len(need) if need else None,
                                             total_units=width(toks, adv), text=PC.vis(t).replace('\r\n', ' ')))
                continue
            nt = '\r\n'.join(' '.join(l) for l in new)
            assert sig(nt) == sig(t), e['label']
            assert ' '.join(PC.vis(nt).split()) == ' '.join(PC.vis(t).split()), e['label']
            widths = [PC.units(' '.join(l), adv) for l in new]
            assert max(widths) <= BUDGET and len(new) <= MAXL
            log['rewrapped'].append(dict(game=game, label=e['label'], old_lines=len(lines),
                                         old_widths=[PC.units(l, adv) for l in lines],
                                         new_lines=len(new), new_widths=widths, new_text=nt))
            e['text'] = nt
            changed = True
        if changed:
            dst = os.path.join(OUT, game, 'msg', 'explain_content_jpn.gmd')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(build_gmd_bytes(doc))
            print(game, '->', dst)
    json.dump(log, open(os.path.join(PC.HERE, 'tmp', 'fix_log.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for g in ('TGAA1', 'TGAA2'):
        rw = [x for x in log['rewrapped'] if x['game'] == g]
        uf = [x for x in log['unfixable'] if x['game'] == g]
        print('%s: rewrapped %d (lines %s), unfixable %d' % (g, len(rw), sorted(set(x['new_lines'] for x in rw)), len(uf)))
        for x in uf:
            print('   TRIM %s needs %s lines, %d units: %s' % (x['label'], x['lines_needed'], x['total_units'], x['text'][:90]))
    print('untouched entries', log['untouched'])


if __name__ == '__main__':
    main()
