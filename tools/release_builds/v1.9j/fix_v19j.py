# -*- coding: utf-8 -*-
"""v1.9j fix (SPEC _issue1_mouth/SPEC_v19j.md): close every thought at a page break.

Reads FRESH extractions of the shipped v1.9i CIAs (fresh_t1upd, fresh_t2upd, fresh_t1dlc) and writes ONLY the changed
gmds to fix_<title>/<contentN>/<rel>. Page split and bracket depth walk = _issue1_mouth/bracket_audit.py (pages are the
chunks starting at <E041, depth carried across the pages of an entry, reset per entry).

Per break (A = page ending with the bracket open, B = next page with visible text):
  rule 1  A ends . ? ! (not ...) and firstB starts Capital or '...'   A +')'             B +'('
  rule 2  A ends ? or ! and firstB starts lowercase                     A +'...)'          B +'(...'
  rule 3  A ends '...' (any dots)                                        A +')'             B +'(...' ('(' if B starts ...)
  rule 4  anything else: drop one trailing , ; :                         A +'...)'          B +'(...' ('(' if B starts ...)
  rule 5  a page that is both B and A gets both edits
  rule 7  A ends in a dash (- -- U+2013 U+2014): keep it                 A +')'             B +'('
  guard   lastA ends in an abbreviation (word of 1-3 letters + '.') or the break is inside quotation marks:
          NOT changed, raw text logged. Any guard / unclassified case STOPS that title.
Placement: A's bracket straight after its last visible character (before trailing tags); B's straight before its first
visible character (after head tags). If the colour at B's insertion point is red (<E006> is the last colour tag of B's
head), the bracket goes before that <E006>, in the colour in force before it (asserted E007/E008). Red at A's
insertion point with no reset -> refused (stop). <E800 n> never touched (asserted by comparing tag sequences).
Width gate: every changed line measured with font00 from the title's UI_cmn_jpn.arc (TGAA1 DLC: TGAA1 base font);
limit 345; line count per page unchanged.

    python -B fix_v19j.py   -> fix_t1upd/, fix_t1dlc/, fix_t2upd/ (only titles that pass), fix_v19j_log.txt,
                               fix_v19j_changes.tsv
"""
import collections, glob, os, re, shutil, sys
G = os.environ['TGAA_ROOT']
sys.path.insert(0, G + '/dlc_icons/tgaa2-en-patch')
sys.path.insert(0, G + '/testimony_pipeline')
sys.stdout.reconfigure(encoding='utf-8')
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes
import pxwidth as P

W = G + '/Final/_new/v1.9j_work'
LIMIT = 345
TITLES = [
    ('TGAA1 base', W + '/fresh_t1upd', W + '/fix_t1upd', W + '/fresh_t1upd/content0/archive/UI_cmn_jpn.arc'),
    ('TGAA1 DLC', W + '/fresh_t1dlc', W + '/fix_t1dlc', W + '/fresh_t1upd/content0/archive/UI_cmn_jpn.arc'),
    ('TGAA2 base', W + '/fresh_t2upd', W + '/fix_t2upd', W + '/fresh_t2upd/content0/archive/UI_cmn_jpn.arc'),
]
TAG = re.compile(r'<[^>]*>')
VIS = re.compile(r'[^<>\s](?![^<]*>)')
COLOUR = re.compile(r'<E00([5-8])>')
DASH = re.compile(r'(-|\u2013|\u2014)$')
ABBR = re.compile(r'(?:^|[^A-Za-z])([A-Za-z]{1,3}\.)$')
# overrides added 2026-09-30 (after the first report)
TITLE_WORDS = ('Mr', 'Mrs', 'Ms', 'Miss', 'Dr', 'Lord', 'Lady', 'Sir', 'Master', 'Madam', 'Inspector', 'Professor',
          'Justice', 'Judge')
TITLE_END = re.compile(r'(?:^|\s)(%s)$' % '|'.join(TITLE_WORDS))
# guard overrides: (title, file, label, last 12 visible chars of A) -> apply the rule anyway
OVERRIDE = {('TGAA2 base', 'content0/script/_output/_sce02_chr103_00_jpn.gmd', 'L_TOPIC_1_00', 'tour, not me.')}


def depth_after(text, d):
    for ch in text:
        if ch == '(':
            d += 1
        elif ch == ')':
            d = max(0, d - 1)
    return d


def open_thought(vis_so_far):
    """Visible text of the currently open thought: from the last unmatched '(' to the end."""
    stack = []
    for k, ch in enumerate(vis_so_far):
        if ch == '(':
            stack.append(k)
        elif ch == ')' and stack:
            stack.pop()
    return vis_so_far[stack[0]:] if stack else vis_so_far


def quote_open(th):
    reasons = []
    if th.count('"') % 2:
        reasons.append('odd straight double quotes')
    if th.count('\u201c') > th.count('\u201d'):
        reasons.append('open curly double quote')
    opens = [m.start() for m in re.finditer(r"(?:^|[\s(])'(?=\w)", th)]
    if opens and not re.search(r"[\w.,!?]'(?=\s|$|[.,!?)])", th[opens[-1] + 2:]):
        reasons.append('open single quote')
    return reasons


def classify(lastA, firstB):
    if DASH.search(lastA):
        return 7
    if lastA.endswith('..'):
        return 3
    if lastA[-1] in '.?!':
        if firstB[:1].isupper() or firstB.startswith('...'):
            return 1
        if lastA[-1] in '?!' and firstB[:1].islower():
            return 2
        return 'UNCLASSIFIED'
    return 4


def colour_before(entry_pages, pi, pos):
    """Last colour tag in force at entry_pages[pi][:pos], walking back through earlier pages."""
    for k in range(pi, -1, -1):
        s = entry_pages[k][:pos] if k == pi else entry_pages[k]
        m = COLOUR.findall(s)
        if m:
            return m[-1]
    return None


def plan_entry(text):
    """Return (chunks, pages_idx, breaks). chunks joined == text. breaks: dicts with A/B chunk indexes etc."""
    chunks = re.split(r'(?=<E041)', text)
    assert ''.join(chunks) == text
    pidx = [k for k, c in enumerate(chunks) if '<E041' in c]
    breaks = []
    d = 0
    vis_so_far = ''
    prev_vis = None
    pending = None  # an A waiting for its B
    for k in pidx:
        pg = chunks[k]
        body = TAG.sub('', pg)
        lines = P.lines(pg)
        if not lines:
            continue
        if pending is not None:
            pending['B'] = k
            breaks.append(pending)
            pending = None
        start = d
        end = depth_after(body, d)
        vis_so_far += body
        if end > 0:
            pending = dict(A=k, start=start, thought=open_thought(vis_so_far))
        d = end
    if pending is not None:
        pending['B'] = None
        breaks.append(pending)
    return chunks, pidx, breaks


def main():
    log = open(W + '/fix_v19j_log.txt', 'w', encoding='utf-8', newline='\n')
    tsv = open(W + '/fix_v19j_changes.tsv', 'w', encoding='utf-8', newline='\n')
    tsv.write('title\tfile\tlabel\tchunk_A\tchunk_B\trule\tred\tA_before\tA_after\tB_before\tB_after\tA_px\tB_px\n')

    def out(s=''):
        print(s)
        log.write(s + '\n')

    summary = {}
    for title, fresh, fixdir, arc in TITLES:
        gfd = W + '/_font_%s.gfd' % title.replace(' ', '_')
        P.font_from_arc(arc, gfd)
        adv = P.advances(gfd)
        out('=== %s  (tree %s, font00 from %s)' % (title, os.path.relpath(fresh, W), os.path.relpath(arc, W)))
        stops, red_cases, rule2, widths = [], [], [], []
        moves, overrides = [], []
        title_key = title
        rules = collections.Counter()
        pages_changed = 0
        ab_pages = 0
        unparsed = []
        new_files = {}
        for f in sorted(glob.glob(os.path.join(fresh, '**', '*.gmd'), recursive=True)):
            raw = open(f, 'rb').read()
            try:
                g = parse_gmd_bytes(raw)
            except Exception as ex:
                unparsed.append(os.path.relpath(f, fresh))
                continue
            rel = os.path.relpath(f, fresh).replace(os.sep, '/')
            file_changed = False
            for e in g['entries']:
                text = e['text'] or ''
                chunks, pidx, breaks = plan_entry(text)
                if not breaks:
                    continue
                if not file_changed:
                    assert build_gmd_bytes(g) == raw, 'gmd writer does not round-trip %s' % rel
                edits = collections.defaultdict(list)   # chunk index -> [(pos, delete_len, insert)]
                pair_rows = []
                for b in breaks:
                    A, B = b['A'], b['B']
                    if B is None:
                        stops.append('%s %s chunk %d: thought open on the last page, no B' % (rel, e['label'], A))
                        continue
                    assert B == A + 1, (rel, e['label'], A, B)
                    pa, pb = chunks[A], chunks[B]
                    va = [m.start() for m in VIS.finditer(pa)]
                    vb = [m.start() for m in VIS.finditer(pb)]
                    k = pa.find('<PAGE>')
                    assert k < 0 or not VIS.search(pa, k), 'visible text after <PAGE> in A %s %s' % (rel, e['label'])
                    la = va[-1]
                    lastA = TAG.sub('', pa[:la + 1]).rstrip()
                    firstB = TAG.sub('', pb[vb[0]:]).lstrip()
                    # a title with no period ending A, a capitalised name starting B ->
                    # the title moves to the start of B ("and Mr" | "Sholmes" -> "and...)" | "(...Mr Sholmes")
                    move = None
                    mt = TITLE_END.search(lastA)
                    if mt and firstB[:1].isupper():
                        tword = mt.group(1)
                        n = len(tword)
                        t0 = va[-n]
                        if pa[t0:la + 1] != tword or pa[t0 - 1] != ' ':
                            stops.append('%s %s chunks %d/%d: title %r not a plain " %s" in raw A: %r'
                                         % (rel, e['label'], A, B, tword, tword, pa))
                            continue
                        move = tword
                        lastA = TAG.sub('', pa[:t0 - 1]).rstrip()
                        la = max(p for p in va if p < t0 - 1)
                        assert pa[la + 1:t0 - 1] == '', 'tag or space between the word and the title: %r' % pa
                    rule = classify(lastA, (move + ' ' + firstB) if move else firstB)
                    guard = []
                    m = ABBR.search(lastA)
                    if m and not lastA.endswith('..'):
                        if any(t == title_key and r == rel and lb == e['label'] and lastA.endswith(s)
                               for t, r, lb, s in OVERRIDE):
                            overrides.append('%s %s chunks %d/%d: guard %r overridden, rule %s'
                                             % (rel, e['label'], A, B, m.group(1), rule))
                        else:
                            guard.append('abbreviation %r' % m.group(1))
                    guard += quote_open(b['thought'])
                    if move and (rule != 4 or lastA[-1] in ',;:'):
                        guard.append('title move with rule %s / trailing %r: not covered' % (rule, lastA[-1]))
                    if guard or rule == 'UNCLASSIFIED':
                        stops.append('%s %s chunks %d/%d rule %s guard %s\n      A raw: %r\n      B raw: %r'
                                     % (rel, e['label'], A, B, rule, guard, pa, pb))
                        continue
                    # A side
                    colA = colour_before([chunks[x] for x in range(len(chunks))], A, la + 1)
                    if colA == '6':
                        stops.append('%s %s chunk %d: red open at A insertion point: %r' % (rel, e['label'], A, pa))
                        continue
                    if rule in (1, 3, 7):
                        a_del, a_ins = 0, ')'
                    elif rule == 2:
                        a_del, a_ins = 0, '...)'
                    else:
                        a_del = 1 if lastA[-1] in ',;:' else 0
                        a_ins = '...)'
                    # B side
                    if rule in (1, 7):
                        b_ins = '('
                    elif rule == 2:
                        b_ins = '(...'
                    else:
                        b_ins = '(' if firstB.startswith('...') else '(...'
                    bpos = vb[0]
                    head = pb[:bpos]
                    red = False
                    hc = list(COLOUR.finditer(head))
                    if hc and hc[-1].group(1) == '6':
                        red = True
                        bpos = hc[-1].start()
                        before = colour_before(chunks, B, bpos)
                        assert before in ('7', '8'), (rel, e['label'], B, before)
                    elif not hc and colour_before(chunks, B, bpos) == '6':
                        stops.append('%s %s chunk %d: red carried into B with no tag to go outside: %r'
                                     % (rel, e['label'], B, pb))
                        continue
                    if move:
                        # delete " Title" from A (la is now the last char before it), bracket after the word
                        edits[A].append((la + 1, len(move) + 1, a_ins))
                        b_ins = b_ins + move + ' '
                        moves.append('%s %s chunks %d/%d: %r moved to B' % (rel, e['label'], A, B, move))
                    else:
                        edits[A].append((la + 1 - a_del, a_del, a_ins))
                    edits[B].append((bpos, 0, b_ins))
                    rules[rule] += 1
                    pair_rows.append((A, B, rule, red, lastA, firstB))
                if not pair_rows:
                    continue
                new_chunks = list(chunks)
                for ci, eds in edits.items():
                    s = chunks[ci]
                    for pos, dl, ins in sorted(eds, reverse=True):
                        s = s[:pos] + ins + s[pos + dl:]
                    new_chunks[ci] = s
                    # tags identical (incl. every <E800 n>), line count identical
                    assert TAG.findall(s) == TAG.findall(chunks[ci]), 'tag sequence changed'
                    lb, la_ = P.lines(chunks[ci]), P.lines(s)
                    assert len(lb) == len(la_), 'line count changed %s %s %d' % (rel, e['label'], ci)
                    assert s.count('\r\n') == chunks[ci].count('\r\n')
                    for x, y in zip(lb, la_):
                        if x != y:
                            w = P.px(y, adv)
                            widths.append((w, P.px(x, adv), rel, e['label'], ci, y))
                    pages_changed += 1
                    if len(eds) == 2:
                        ab_pages += 1
                for A, B, rule, red, lastA, firstB in pair_rows:
                    def edge_a(s):
                        return TAG.sub('', s).replace('\r\n', ' / ').strip()[-40:]

                    def edge_b(s):
                        return TAG.sub('', s).replace('\r\n', ' / ').strip()[:40]
                    wa = max(P.px(l, adv) for l in P.lines(new_chunks[A]))
                    wb = max(P.px(l, adv) for l in P.lines(new_chunks[B]))
                    tsv.write('%s\t%s\t%s\t%d\t%d\t%s\t%s\t%s\t%s\t%s\t%s\t%d\t%d\n' % (
                        title, rel, e['label'], A, B, rule, red, edge_a(chunks[A]), edge_a(new_chunks[A]),
                        edge_b(chunks[B]), edge_b(new_chunks[B]), wa, wb))
                    if red:
                        red_cases.append('%s %s chunk %d (B, rule %s)\n      before: %r\n      after:  %r'
                                         % (rel, e['label'], B, rule, chunks[B][:160], new_chunks[B][:160]))
                    if rule == 2:
                        rule2.append('%s %s chunks %d/%d: %r | %r' % (rel, e['label'], A, B, edge_a(new_chunks[A]),
                                                                      edge_b(new_chunks[B])))
                e['text'] = ''.join(new_chunks)
                file_changed = True
            if file_changed:
                nb = build_gmd_bytes(g)
                g2 = parse_gmd_bytes(nb)
                assert [x['label'] for x in g2['entries']] == [x['label'] for x in g['entries']]
                new_files[rel] = nb
        over = [w for w in widths if w[0] > LIMIT]
        worst = max(widths) if widths else None
        out('  unparsed gmds skipped (as bracket_audit.py): %d %s' % (len(unparsed), unparsed[:5]))
        out('  breaks fixed per rule: %s; pages changed %d (of which both B and A = rule 5: %d); gmds %d'
            % (dict(sorted(rules.items())), pages_changed, ab_pages, len(new_files)))
        out('  changed lines measured: %d; worst %s px %s' % (len(widths), worst[0] if worst else '-',
                                                             (worst[2:5], worst[5]) if worst else ''))
        out('  lines over %d: %d' % (LIMIT, len(over)))
        for w in over:
            out('    OVER %d (was %d) %s %s chunk %d: %s' % w)
        out('  red-span cases (bracket placed before the <E006>): %d' % len(red_cases))
        for r in red_cases:
            out('    ' + r)
        out('  rule 2 cases: %d' % len(rule2))
        for r in rule2:
            out('    ' + r)
        out('  title moves (title word moved from the end of A to the start of B): %d' % len(moves))
        for r in moves:
            out('    ' + r)
        out('  guard overrides: %d' % len(overrides))
        for r in overrides:
            out('    ' + r)
        out('  STOP conditions (guard / unclassified / refused): %d' % len(stops))
        for s in stops:
            out('    ' + s)
        stopped = bool(stops or over)
        if os.path.isdir(fixdir):
            shutil.rmtree(fixdir)
        if stopped:
            out('  TITLE STOPPED: no fix dir written, not built.')
        else:
            for rel, nb in new_files.items():
                p = os.path.join(fixdir, *rel.split('/'))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, 'wb').write(nb)
            out('  wrote %d gmds to %s' % (len(new_files), os.path.relpath(fixdir, W)))
        summary[title] = dict(rules=dict(rules), pages=pages_changed, ab=ab_pages, gmds=len(new_files),
                              worst=worst[0] if worst else None, over=len(over), red=len(red_cases),
                              rule2=len(rule2), moves=len(moves), overrides=len(overrides), stops=len(stops),
                              stopped=stopped)
        out()
    out('SUMMARY')
    for t, s in summary.items():
        out('  %s: %s' % (t, s))
    log.close()
    tsv.close()


if __name__ == '__main__':
    main()
