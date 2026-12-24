# -*- coding: utf-8 -*-
"""Re-wrap every bubble-mode page with a line over BUDGET px.

Rules (memories rewrap-before-rewrite, three-line-conversation-page-clips):
  * move \\r\\n only; never change a word, punctuation or tag; tags stay glued
    to the word they precede/follow (a token is a run of tags and non-space
    characters);
  * a bubble page holds at most 2 lines (the corpus maximum is 2); if two
    lines <= BUDGET cannot hold the page, split it with the project's
    <E023><PAGE> continuation recipe: page B starts with the page's own
    <E041 a b> and the <E025 x> in force at the split, plus the active
    <E006>/<E007> emphasis if one is open (the corpus does the same);
  * pages carrying hand-layout tags (<CNTR>, <SIZE, <RUBY>, <RT>) are left
    alone and reported.

Inputs : tmp/audit.json from bubble_audit.py (mode, key, label, page, width).
Outputs: out/<game>/<relpath>.gmd for every changed file, tmp/fix_log.json.
Asserts per edited entry: token sequence (words+tags, whitespace-agnostic,
recipe insertions removed) identical; every touched page's lines <= BUDGET;
the gmd null round-trips before it is edited.
"""
import json
import os
import re
import sys

import corpus
import bubble
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes

BUDGET = 290
MAXL = 2
HERE = corpus.HERE
OUT = os.path.join(HERE, 'out')
TOKEN = re.compile(r'(?:<[^>]*>|[^\s<])+')
SEP = re.compile(r'\s+')
LEAD = re.compile(r'^(?:\s|<[^>]*>)*')
TAIL = re.compile(r'(?:\s|<[^>]*>)*$')
E041 = re.compile(r'<E041(?:\s[^>]*)?>')
E025 = re.compile(r'<E025(?:\s[^>]*)?>')
EMPH = re.compile(r'<E00[567]>')
SPECIAL = ('<CNTR>', '<SIZE ', '<RUBY>', '<RT>')
SENT = re.compile(r'(?:[.!?…]|\.{3})[\'")\]]*(?:<[^>]*>)*$')
CLAUSE = re.compile(r'[,;:](?:<[^>]*>)*$')


def tokens(body):
    """[(token, following_separator)] ; separators are the raw whitespace."""
    out = []
    pos = 0
    for m in TOKEN.finditer(body):
        if out:
            out[-1][1] = body[pos:m.start()]
        else:
            assert body[:m.start()].strip() == ''
        out.append([m.group(0), ''])
        pos = m.end()
    return out


def width(toks, adv):
    """px of a run of tokens joined by their own separators (a break replaces
    the last separator, so it is not counted)."""
    s = ''
    for i, (t, sep) in enumerate(toks):
        s += t
        if i < len(toks) - 1:
            s += ' ' if '\n' in sep or '\r' in sep else sep
    return bubble.px(s, adv)


def join(toks, breaks):
    """Rebuild text from tokens with line breaks after the given token indices."""
    s = ''
    for i, (t, sep) in enumerate(toks):
        s += t
        if i == len(toks) - 1:
            break
        if i in breaks:
            s += '\r\n'
        elif '\n' in sep or '\r' in sep:
            s += ' '
        else:
            s += sep
    return s


def best_lines(toks, adv, maxl=MAXL):
    """Balanced wrap into <= maxl lines, each <= BUDGET. Returns set of break
    indices or None. Balanced = minimise the widest line."""
    n = len(toks)
    if n == 0:
        return set()
    if width(toks, adv) <= BUDGET:
        return set()
    if maxl >= 2:
        best = None
        for i in range(1, n):
            a, b = width(toks[:i], adv), width(toks[i:], adv)
            m = max(a, b)
            if m <= BUDGET and (best is None or m < best[0]):
                best = (m, i - 1)
        if best is not None:
            return {best[1]}
    return None


def split_point(toks, adv):
    """Token index to start page B at, so both halves wrap into <= 2 lines.
    Class order: after a sentence end, then after a clause mark, then anywhere;
    within a class the most balanced split (px) wins. A class is skipped when
    its best split leaves a fragment under a quarter of the page ("(Haah,")."""
    n = len(toks)
    total = width(toks, adv)
    by_class = {0: [], 1: [], 2: []}
    for i in range(1, n):
        if best_lines(toks[:i], adv) is None or best_lines(toks[i:], adv) is None:
            continue
        prev = toks[i - 1][0]
        cls = 0 if SENT.search(prev) else (1 if CLAUSE.search(prev) else 2)
        a, b = width(toks[:i], adv), width(toks[i:], adv)
        by_class[cls].append((abs(a - b), i, min(a, b)))
    for cls in (0, 1, 2):
        ok = [c for c in by_class[cls] if c[2] >= total * 0.25] or (by_class[cls] if cls == 2 else [])
        if ok:
            return min(ok)[1]
    return None


def sig(text):
    """Word+tag sequence of an entry with the recipe's insertions removed:
    \\r\\n and <PAGE>, <E023>, <E041>, <E025>, <E006>, <E007> tags (the ones a split
    duplicates). Whitespace-agnostic."""
    t = text.replace('<PAGE>', ' ').replace('<E023>', ' ')
    t = E041.sub(' ', E025.sub(' ', t))
    t = re.sub(r'<E00[67]>', ' ', t)
    return ' '.join(TOKEN.findall(t))


def rewrap_entry(text, pages_to_fix, adv, log, where):
    """pages_to_fix: set of page indices (in the original split). Returns new text."""
    pages = text.split('<PAGE>')
    out_pages = []
    last_e041 = None
    for idx, p in enumerate(pages):
        m = E041.findall(p)
        if idx not in pages_to_fix:
            out_pages.append(p)
            if m:
                last_e041 = m[-1]
            continue
        lead = LEAD.match(p).group(0)
        tail = TAIL.search(p).group(0)
        body = p[len(lead):len(p) - len(tail)] if len(tail) else p[len(lead):]
        assert lead + body + tail == p
        if any(s in p for s in SPECIAL):
            log.append(dict(where=where, page=idx, action='SKIP hand-laid-out page'))
            out_pages.append(p)
            continue
        toks = tokens(body)
        if not toks:
            out_pages.append(p)
            continue
        before_lines = [bubble.px(l, adv) for l in bubble.page_lines(p)]
        brk = best_lines(toks, adv)
        if brk is not None:
            new_body = join(toks, brk)
            newp = lead + new_body + tail
            out_pages.append(newp)
            log.append(dict(where=where, page=idx, action='rewrap',
                            before=bubble.vis(p).strip(), after=bubble.vis(newp).strip(),
                            before_px=before_lines,
                            after_px=[bubble.px(l, adv) for l in bubble.page_lines(newp)]))
            if m:
                last_e041 = m[-1]
            continue
        # needs a page split
        sp = split_point(toks, adv)
        speaker = (E041.findall(lead) or [last_e041])[-1]
        if sp is None or speaker is None:
            log.append(dict(where=where, page=idx, action='FAIL cannot split (no speaker or no split point)'))
            out_pages.append(p)
            continue
        a_toks, b_toks = toks[:sp], toks[sp:]
        a_text = join(a_toks, best_lines(a_toks, adv))
        b_text = join(b_toks, best_lines(b_toks, adv))
        head_a = lead + a_text
        e025 = (E025.findall(head_a) or [''])[-1]
        emph = EMPH.findall(head_a)
        carry = emph[-1] if emph and emph[-1] != '<E005>' else ''
        page_a = head_a + '<E023>'
        page_b = '\r\n' + speaker + e025 + carry + b_text + tail
        out_pages.append(page_a)
        out_pages.append(page_b)
        log.append(dict(where=where, page=idx, action='split',
                        before=bubble.vis(p).strip(),
                        after=bubble.vis(page_a).strip() + ' <PAGE> ' + bubble.vis(page_b).strip(),
                        before_px=before_lines,
                        after_px=[[bubble.px(l, adv) for l in bubble.page_lines(page_a)],
                                  [bubble.px(l, adv) for l in bubble.page_lines(page_b)]],
                        speaker=speaker, e025=e025, carry=carry))
        if m:
            last_e041 = m[-1]
    new = '<PAGE>'.join(out_pages)
    # invariants
    assert sig(new) == sig(text), where
    assert ' '.join(bubble.vis(new).split()) == ' '.join(bubble.vis(text).split()), where
    return new


def main():
    rows = json.load(open(os.path.join(HERE, 'tmp', 'audit.json'), encoding='utf-8'))
    # pages to fix: any bubble page with a line > BUDGET; '?' pages too when they
    # are 2-line rewrappable (a 290 wrap is also valid in the 345 top box)
    todo = {}
    for r in rows:
        if r['width'] > BUDGET and r['mode'] in ('bubble', '?'):
            todo.setdefault((r['game'], r['key']), {}).setdefault(r['label'], {}).setdefault(r['page'], r['mode'])
    log = []
    changed = []
    for (game, key), labels in sorted(todo.items()):
        adv = corpus.advances(game)
        assert '::' not in key, 'arc member edits not needed by this audit: ' + key
        src = os.path.join(corpus.TREES[game], key.replace('/', os.sep))
        blob = open(src, 'rb').read()
        doc = parse_gmd_bytes(blob)
        assert build_gmd_bytes(doc) == blob, 'null round-trip failed: ' + src
        n_changed = 0
        for i, e in enumerate(doc['entries']):
            lab = e['label'] or '#%d' % i
            if lab not in labels:
                continue
            pages = labels[lab]
            unsure = {p for p, mode in pages.items() if mode == '?'}
            where = '%s %s %s' % (game, key, lab)
            new = rewrap_entry(e['text'], set(pages), adv, log, where)
            # a '?' page may only be re-wrapped, never split
            for ent in log:
                if ent['where'] == where and ent['page'] in unsure and ent['action'] == 'split':
                    # never split a page we could not classify: redo without it
                    log[:] = [x for x in log if x['where'] != where]
                    new = rewrap_entry(e['text'], set(pages) - unsure, adv, log, where)
                    log.append(dict(where=where, page=ent['page'], action='SKIP unclassified page needs a split'))
                    break
            if new != e['text']:
                e['text'] = new
                n_changed += 1
        if n_changed:
            out = os.path.join(OUT, game, key.replace('/', os.sep))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(build_gmd_bytes(doc))
            # the written file must parse back to exactly the edited document
            back = parse_gmd_bytes(open(out, 'rb').read())
            assert [x['text'] for x in back['entries']] == [x['text'] for x in doc['entries']]
            changed.append((game, key, n_changed))
    json.dump(log, open(os.path.join(HERE, 'tmp', 'fix_log.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    acts = {}
    for ent in log:
        acts[ent['action'].split()[0]] = acts.get(ent['action'].split()[0], 0) + 1
    print('files changed:', len(changed), ' entries:', sum(c for _, _, c in changed), ' actions:', acts)
    for game in corpus.TREES:
        print('  %-10s files %3d  entries %4d' % (game, sum(1 for g, _, _ in changed if g == game),
                                                  sum(c for g, _, c in changed if g == game)))
    for ent in log:
        if ent['action'].startswith(('SKIP', 'FAIL')):
            print('  ', ent)


if __name__ == '__main__':
    main()
