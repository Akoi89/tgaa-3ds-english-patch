# -*- coding: utf-8 -*-
"""TGAA scream-gap / hyphen-gap scan (read-only).  See SPEC.md in this folder.

Run:  python scan.py            (uses _trees/ extracted by extract.py, caches parsed gmds in _gmds.pkl)
Writes A_capcom_breaks.tsv, B_shipped_hits.tsv, scan_stats.json, mapping_sample.txt

Text model: rows are separated by CR LF in the parsed gmd text (the spec's "literal \\n"); a page is a
segment started by <E041 ...> or ended by <PAGE>.  Visible text = tags removed (RUBY folded to base).
"""
import sys, re, os, json, pickle, random, collections, difflib
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/testimony_pipeline'))
sys.stdout.reconfigure(encoding='utf-8')
from gmdwalk import gmds

H = os.path.dirname(os.path.abspath(__file__)) + os.sep
CHRON = (os.environ['TGAA_ROOT'] + r'/TGAAC Steam/nativeDX11x64')
LABELS = [('T1base', 'TGAA1', 'base', 'GO'), ('T1dlc', 'TGAA1', 'dlc', 'GO'),
          ('T2base', 'TGAA2', 'base', 'BB'), ('T2dlc', 'TGAA2', 'dlc', 'BB')]
TAG = re.compile(r'<[^>]*>')
RUBY = re.compile(r'<RUBY>\s*<RB>(.*?)</RB>\s*<RT>.*?</RT>\s*</RUBY>', re.S)
SPLIT = re.compile(r'(<E041[^>]*>|<PAGE>)')
JP = re.compile(r'[\u3040-\u30ff\u3400-\u9fff\uff66-\uff9f]')
LET = re.compile(r'[A-Za-z]')
SEPCH = {' ': ' ', 'R': '\u23ce', 'P': '\u00b6', '': ''}   # row = ⏎, page = ¶


def load():
    pk = H + '_gmds.pkl'
    if os.path.exists(pk):
        return pickle.load(open(pk, 'rb'))
    out = {l: gmds(H + '_trees/' + l) for l, _, _, _ in LABELS}
    ch = gmds(CHRON)
    eng = {k: v for k, v in ch.items() if '_eng' in k}
    pickle.dump((out, eng), open(pk, 'wb'))
    return out, eng


def vis(s):
    return TAG.sub('', RUBY.sub(lambda m: m.group(1), s))


def build(text):
    """-> dict(pages=[[row,...],...], T=[tok], S=[sep after tok], L=[(page,row)])"""
    parts = SPLIT.split(text)
    segs = [parts[0]]
    for i in range(1, len(parts), 2):
        segs.append(parts[i + 1] if parts[i] == '<PAGE>' else parts[i] + parts[i + 1])
    pages = []
    for sg in segs:
        rows = []
        for r in re.split(r'\r?\n', sg):
            v = ' '.join(vis(r).split())
            if v:
                rows.append(v)
        if rows:
            pages.append(rows)
    T, S, L = [], [], []
    for pi, rows in enumerate(pages):
        for ri, row in enumerate(rows):
            toks = row.split(' ')
            for ti, tk in enumerate(toks):
                T.append(tk)
                L.append((pi, ri))
                if ti < len(toks) - 1:
                    S.append(' ')
                elif ri < len(rows) - 1:
                    S.append('R')
                elif pi < len(pages) - 1:
                    S.append('P')
                else:
                    S.append('')
    return dict(pages=pages, T=T, S=S, L=L)


def letters(t):
    return re.sub(r'[^A-Za-z]', '', t)


def is_scream(t):
    return re.search(r'(.)\1\1', letters(t).lower()) is not None


def hy_left(t):
    """token ends with letter + single hyphen"""
    return len(t) >= 2 and t[-1] == '-' and LET.match(t[-2]) is not None


def kind(a, b):
    if is_scream(a) and is_scream(b):
        return 'scream'
    if hy_left(a) and b and LET.match(b[0]):
        return 'hyphen'
    return None


def is_english(text):
    v = vis(text)
    jp = len(JP.findall(v))
    return jp <= len(LET.findall(v)) and bool(LET.search(v))


def render(e, a, b):
    """tokens a..b inclusive with separators; row break shown as the open-box char"""
    out = []
    for i in range(max(a, 0), min(b + 1, len(e['T']))):
        out.append(e['T'][i])
        if i < b:
            out.append(SEPCH[e['S'][i]])
    return ''.join(out)


def strip_punct(t):
    return re.sub(r'^[^A-Za-z0-9]+|[^A-Za-z0-9]+$', '', t)


def joined_ok(x, L, R):
    """x is one shipped token standing for the Capcom pair L,R written without a gap"""
    if x == L + R:
        return True
    if hy_left(L):
        a, b = strip_punct(x).lower(), strip_punct(L[:-1] + R).lower()
        if a == b:
            return True          # hyphen dropped: where-/abouts -> whereabouts, hand-/written -> handwritten
    if is_scream(L) and is_scream(R):
        lx, lL, lR = letters(x).lower(), letters(L).lower(), letters(R).lower()
        return bool(lx) and is_scream(x) and len(lx) >= (len(lL) + len(lR)) // 2 and set(lx) <= set(lL + lR) and lx[0] == lL[0] and lx[-1] == lR[-1]
    return False


def sig(t):
    return re.sub(r'(.)\1+', r'\1', letters(t).lower())


def ck(t):
    """comparison key: scream words compare by their run-collapsed letters, so a re-wrapped scream
    with a different letter count still lines up; everything else compares exactly"""
    return ('S', sig(t)) if is_scream(t) else t


def locate(e, T, i, ordinal):
    """Find in entry e the spot where tokens T[i], T[i+1] (a pair) sit, using context of
    the entry T-stream (tokens list of the OTHER text).  Returns (class, sep, pos_in_e, extra)."""
    et = e['T']
    cet = e.setdefault('CK', [ck(t) for t in et])
    L, R = T[i], T[i + 1]
    kL, kR = ck(L), ck(R)
    pos = collections.defaultdict(list)
    for j, t in enumerate(cet):
        pos[t].append(j)
    for w in (2, 1, 0):
        P = [ck(t) for t in T[max(i - w, 0):i]]
        N = [ck(t) for t in T[i + 2:i + 2 + w]]
        m = []
        for j in pos.get(kL, []):
            if j + 1 < len(et) and cet[j + 1] == kR and cet[max(j - len(P), 0):j] == P and cet[j + 2:j + 2 + len(N)] == N:
                m.append(j)
        if m:
            j = m[min(ordinal, len(m) - 1)]
            return ('FOUND', e['S'][j], j, len(m))
        # joined
        mj = []
        for j in range(len(et)):
            if joined_ok(et[j], L, R) and cet[max(j - len(P), 0):j] == P and cet[j + 1:j + 1 + len(N)] == N:
                mj.append(j)
        if mj:
            j = mj[min(ordinal, len(mj) - 1)]
            return ('JOINED', '', j, len(mj))
    # reworded: anchor on the single tokens before and after
    P1 = ck(T[i - 1]) if i > 0 else None
    N1 = ck(T[i + 2]) if i + 2 < len(T) else None
    cands = []
    if P1 is not None and N1 is not None:
        for a in pos.get(P1, []):
            for b in range(a + 1, min(a + 9, len(et))):
                if cet[b] == N1:
                    cands.append((a, b)); break
    elif N1 is not None:
        for b in pos.get(N1, []):
            cands.append((max(b - 4, 0) - 1, b))
    elif P1 is not None:
        for a in pos.get(P1, []):
            cands.append((a, min(a + 4, len(et))))
    if cands:
        a, b = cands[min(ordinal, len(cands) - 1)]
        mid = et[a + 1:b]
        if any(joined_ok(x, L, R) for x in mid):
            return ('JOINED', '', a + 1, 1)
        pre = lambda t: letters(t).lower()[:4]
        ev = any(pre(x) and (pre(x) == pre(L) or pre(x) == pre(R)) for x in mid) or any(is_scream(x) for x in mid)
        if ev:
            return ('REWORDED', '', a + 1, (a, b, len(cands)))
        return ('NOT_FOUND', '', a + 1, ('rewritten_spot_absent', a, b))
    return ('NOT_FOUND', '', -1, 0)


def sep_class(sep):
    return {' ': 'SPACE', 'R': 'ROWBREAK', 'P': 'PAGEBREAK'}[sep]


def tsv(path, rows, header):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(header) + '\n')
        for r in rows:
            f.write('\t'.join(str(x).replace('\t', ' ').replace('\r', ' ').replace('\n', ' ') for x in r) + '\n')


def main():
    out, eng = load()
    # ---- Chronicles index
    def game_of(k):
        return k.split('::')[-1].split('/')[0]

    def stem_of(k):
        return re.sub(r'_(eng|jpn)\.gmd$', '', k.split('/')[-1]).lstrip('_')

    cap_idx = collections.defaultdict(list)
    for k in eng:
        cap_idx[(game_of(k), stem_of(k))].append(k)
    cap_built = {}

    def cap_entry(k, lab):
        key = (k, lab)
        if key not in cap_built:
            cap_built[key] = build(eng[k][lab])
        return cap_built[key]

    # unique capcom entries for corpus-wide stats and for content fallback
    uniq = {}
    for k, labs in eng.items():
        for lab, t in labs.items():
            uniq.setdefault((game_of(k), stem_of(k), lab, t), (k, lab))
    # shingle index for content fallback
    shing = collections.defaultdict(set)   # (game, shingle) -> set of (k, lab)
    for (g, s, lab, t), (k, lb) in uniq.items():
        if g not in ('GO', 'BB'):
            continue
        w = [x.lower() for x in build(t)['T']]
        for a in range(len(w) - 3):
            shing[(g, tuple(w[a:a + 4]))].add((k, lb))

    # ---- corpus-wide Capcom stats (unique entries)
    cap_pair = collections.defaultdict(lambda: collections.Counter())   # (kind,L,R) -> sep counter
    cap_tot = collections.Counter()
    for (g, s, lab, t), (k, lb) in uniq.items():
        e = build(t)
        T, S = e['T'], e['S']
        for i in range(len(T) - 1):
            kd = kind(T[i], T[i + 1])
            if kd and S[i] in (' ', 'R', 'P'):
                cap_pair[(kd, T[i], T[i + 1])][S[i]] += 1
                cap_tot[(kd, S[i])] += 1

    # ---- shipped entries, mapping
    A_rows, B_rows = [], []
    stats = collections.defaultdict(collections.Counter)
    sims = collections.defaultdict(list)
    sample_pool = []
    HEAD = ['game', 'part', 'file', 'label', 'page', 'row', 'class', 'shipped_row_text', 'capcom_text_around_spot']
    shipped = {}   # (lab, key, label) -> (entry, capcom (k,lab) or None, maptype)
    for lab, game, part, cg in LABELS:
        g = out[lab]
        for k, labs in g.items():
            s = stem_of(k)
            for label, text in labs.items():
                st = stats[(game, part)]
                if not is_english(text):
                    st['entries_skipped_japanese' if JP.search(vis(text)) else 'entries_skipped_no_visible_text'] += 1
                    continue
                st['entries_english'] += 1
                e = build(text)
                st['rows'] += sum(len(p) for p in e['pages'])
                cand = [x for x in cap_idx.get((cg, s), []) if label in eng[x]]
                if not cand:
                    cand = [x for x in cap_idx.get(('msgCommon', s), []) if label in eng[x]]
                mt = None
                best = None
                if cand:
                    for c in cand:
                        ce = cap_entry(c, label)
                        sim = 1.0 if ce['T'] == e['T'] else difflib.SequenceMatcher(None, ce['T'], e['T'], autojunk=False).ratio() if (ce['T'] and e['T']) else 0.0
                        if best is None or sim > best[0]:
                            best = (sim, (c, label))
                    mt = 'stem+label'
                    if best[0] < 0.5:
                        best = None
                        mt = None
                if best is None and len(e['T']) >= 8:
                    w = [x.lower() for x in e['T']]
                    votes = collections.Counter()
                    sh = [tuple(w[a:a + 4]) for a in range(len(w) - 3)]
                    for x in sh:
                        for c in shing.get((cg, x), ()):
                            votes[c] += 1
                    if votes:
                        c, n = votes.most_common(1)[0]
                        if n >= 0.5 * len(sh):
                            ce = cap_entry(c[0], c[1])
                            sim = difflib.SequenceMatcher(None, ce['T'], e['T'], autojunk=False).ratio()
                            if sim >= 0.5:
                                best = (sim, c); mt = 'content'
                if best is None:
                    st['entries_unmapped'] += 1
                    shipped[(lab, k, label)] = (e, None, None)
                else:
                    st['entries_mapped_' + mt] += 1
                    sims[(game, part, mt)].append(best[0])
                    shipped[(lab, k, label)] = (e, best[1], mt)
                    sample_pool.append((lab, k, label, best[1], best[0], mt))

    # ---- mapping verification
    random.seed(20261001)
    stem_pool = [x for x in sample_pool if x[5] == 'stem+label' and len(build(out[x[0]][x[1]][x[2]])['T']) >= 6]
    with open(H + 'mapping_sample.txt', 'w', encoding='utf-8') as f:
        for lab, k, label, c, sim, mt in random.sample(stem_pool, 20):
            a = ' '.join(build(out[lab][k][label])['T'][:30])
            b = ' '.join(build(eng[c[0]][c[1]])['T'][:30])
            f.write('%s %s [%s]  sim=%.3f\n  3DS : %s\n  CAPC: %s\n  cap=%s\n\n' % (lab, k, label, sim, a, b, c[0]))

    # ---- A: Capcom breaks, followed forward
    for (lab, k, label), (e, c, mt) in shipped.items():
        game, part = [(g, p) for l, g, p, _ in LABELS if l == lab][0]
        stats[(game, part)]['A_entries_in_population'] += 1 if c else 0
        if not c:
            continue
        ce = cap_entry(*c)
        T, S, L = ce['T'], ce['S'], ce['L']
        ordc = collections.Counter()
        for i in range(len(T) - 1):
            if S[i] != 'R':
                continue
            kd = kind(T[i], T[i + 1])
            if not kd:
                continue
            ordn = ordc[(T[i], T[i + 1])]
            ordc[(T[i], T[i + 1])] += 1
            cls, sep, j, extra = locate(e, T, i, ordn)
            note = ''
            if cls == 'FOUND':
                klass = sep_class(sep)
                if klass == 'SPACE':
                    klass = 'SPACE_MIDROW'
                pg, rw = e['L'][j]
                srow = e['pages'][pg][rw] + (SEPCH['R'] + e['pages'][pg][rw + 1] if sep == 'R' and rw + 1 < len(e['pages'][pg]) else '') + ((SEPCH['P'] + e['pages'][pg + 1][0]) if sep == 'P' and pg + 1 < len(e['pages']) else '')
                if extra > 1:
                    note = 'ambiguous_matches=%d' % extra
            elif cls == 'JOINED':
                klass = 'JOINED'
                pg, rw = e['L'][j]
                srow = e['pages'][pg][rw]
            elif cls == 'REWORDED':
                klass = 'REWORDED'
                a, b, n = extra
                pg, rw = e['L'][min(max(j, 0), len(e['T']) - 1)]
                srow = render(e, a, b)
                if any(kind(e['T'][x], e['T'][x + 1]) and e['S'][x] == ' ' for x in range(a, min(b, len(e['T']) - 1))):
                    note = 'shipped_has_space_pair_in_reworded_span'
                else:
                    note = 'reworded_no_space_gap_in_span:' + ''.join(sorted(set(e['S'][a:b])))
            else:
                klass = 'NOT_FOUND'; pg = rw = ''; srow = ''
                if isinstance(extra, tuple):
                    _, a0, b0 = extra
                    pg, rw = e['L'][min(a0 + 1, len(e['T']) - 1)]
                    srow = render(e, a0, b0)
                    note = 'rewritten_spot_absent'
            cap_ctx = render(ce, i - 3, i + 4)
            if set(letters(T[i]).lower()) == {'x'}:
                note = (note + ' ' if note else '') + 'placeholder_xxx_text'
            A_rows.append([game, part, k, label, pg, rw, klass, srow, cap_ctx, kd, mt, T[i], T[i + 1], ce['L'][i][0], ce['L'][i][1], note, c[0]])
            stats[(game, part)]['A_%s_%s' % (kd, klass)] += 1
            stats[(game, part)]['A_%s_total' % kd] += 1
    mapped_q = set()
    for (lab, k, label), (e, c, mt) in shipped.items():
        if c:
            mapped_q.add((game_of(c[0]), stem_of(c[0]), c[1], eng[c[0]][c[1]]))
    unc = []
    for q, (k, lb) in uniq.items():
        ce = build(q[3]); T, S = ce['T'], ce['S']
        for i in range(len(T) - 1):
            if S[i] == 'R' and kind(T[i], T[i + 1]):
                unc.append([q[0], k, lb, kind(T[i], T[i + 1]), 'COVERED' if q in mapped_q else 'NO_SHIPPED_COUNTERPART', render(ce, i - 3, i + 4)])
    unc.sort()
    tsv(H + 'A_all_capcom_breaks_coverage.tsv', unc, ['capcom_game', 'capcom_file', 'label', 'kind', 'status', 'capcom_text'])
    for x in unc:
        stats[('coverage', x[3] + '_' + x[4])]['n'] += 1
    HA = HEAD + ['kind', 'map_type', 'left_tok', 'right_tok', 'cap_page', 'cap_row', 'note', 'capcom_file']
    A_rows.sort(key=lambda r: (r[0], r[1], r[2], r[3], r[13], r[14]))
    tsv(H + 'A_capcom_breaks.tsv', A_rows, HA)

    # ---- B: shipped text scanned backward
    stut = collections.Counter()
    for (lab, k, label), (e, c, mt) in shipped.items():
        game, part = [(g, p) for l, g, p, _ in LABELS if l == lab][0]
        for t, sp in zip(e['T'], e['S']):
            if re.match(r'^[A-Za-z]-[A-Za-z]', t) and not t.startswith(('x-', 'X-')):
                stut[(game, part, 'gapless_letter-letter_tokens')] += 1
            if re.match(r'^[A-Za-z]-$', t) and sp == ' ':
                stut[(game, part, 'single_letter_hyphen_then_space_tokens')] += 1
    for kk, v in stut.items():
        stats[(kk[0], kk[1])][kk[2]] = v
    for (lab, k, label), (e, c, mt) in shipped.items():
        game, part = [(g, p) for l, g, p, _ in LABELS if l == lab][0]
        T, S, L = e['T'], e['S'], e['L']
        ce = cap_entry(*c) if c else None
        ordc = collections.Counter()
        for i in range(len(T) - 1):
            kd = kind(T[i], T[i + 1])
            if not kd:
                continue
            ordn = ordc[(T[i], T[i + 1])]
            ordc[(T[i], T[i + 1])] += 1
            if S[i] != ' ':
                continue   # only mid-row gaps are the B population
            stats[(game, part)]['B_%s_midrow_pairs' % kd] += 1
            if ce is None:
                klass = 'NO_SOURCE'; cap_ctx = ''
            else:
                cls, sep, j, extra = locate(ce, T, i, ordn)
                if cls == 'FOUND':
                    klass = {' ': 'CAPCOM_SPACE', 'R': 'CAPCOM_NEWLINE', 'P': 'CAPCOM_PAGE'}[sep]
                    cap_ctx = render(ce, j - 3, j + 4)
                elif cls == 'JOINED':
                    klass = 'CAPCOM_JOINED'; cap_ctx = render(ce, j - 3, j + 3)
                elif cls == 'REWORDED':
                    a, b, n = extra
                    klass = 'REWORDED'; cap_ctx = render(ce, a, b)
                else:
                    klass = 'NOT_FOUND'; cap_ctx = ''
                    if isinstance(extra, tuple):
                        cap_ctx = render(ce, extra[1], extra[2])
            pg, rw = L[i]
            cp = cap_pair.get((kd, T[i], T[i + 1]), collections.Counter())
            if kd == 'hyphen' and len(letters(T[i])) == 1 + (1 if T[i][0].isupper() and False else 0):
                klass_note = 'stutter_single_letter'
            else:
                klass_note = ''
            B_rows.append([game, part, k, label, pg, rw, klass, e['pages'][pg][rw], cap_ctx, kd, mt or '',
                           T[i], T[i + 1], cp[' '], cp['R'], cp['P'], klass_note, c[0] if c else ''])
            stats[(game, part)]['B_%s_%s' % (kd, klass)] += 1
    HB = HEAD + ['kind', 'map_type', 'left_tok', 'right_tok', 'capcom_corpus_pair_space', 'capcom_corpus_pair_newline', 'capcom_corpus_pair_page', 'note', 'capcom_file']
    B_rows.sort(key=lambda r: (r[0], r[1], r[2], r[3], r[4], r[5]))
    tsv(H + 'B_shipped_hits.tsv', B_rows, HB)

    # ---- stats out
    sd = {'%s/%s' % k: dict(v) for k, v in stats.items()}
    sd['capcom_corpus'] = {'unique_entries': len(uniq), 'pair_counts': {'%s/%s' % k: v for k, v in cap_tot.items()}}
    sd['mapping_sim'] = {'%s/%s/%s' % k: dict(n=len(v), exact=sum(1 for x in v if x == 1.0), ge90=sum(1 for x in v if x >= .9),
                                              ge50=sum(1 for x in v if x >= .5)) for k, v in sims.items()}
    json.dump(sd, open(H + 'scan_stats.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(json.dumps(sd, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
