# -*- coding: utf-8 -*-
"""Stage corrected script gmds for the <E293> Present/Examine prompt pages (v19n text).
Reads the shipped trees extracted by extract_v19n.py. Writes only under _gaps\\v19n\\text and the scratch job."""
import collections
import difflib
import hashlib
import os
import re
import shutil
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cands import *  # noqa: E402,F401,F403
import cands

OUTROOT = (os.environ['TGAA_ROOT'] + r'\_gaps\v19n\text')
LOG = os.path.join(J, 'verify_log.txt')
STATE = os.path.join(OUTROOT, 'STATE.md')
TAGRE = re.compile(r'<[^>]*>')
BUDGET = 290
OVER = 306

# (game, file, label, entry index, kind, split token index or None, set)
PLAN = [
    ('TGAA1', '_sce02_c107_0001', 'L_EVI_START', 33, 'split', 10, 'main'),
    ('TGAA1', '_sce02_c107_0005', 'L_EVI_START', 4, 'split', 6, 'main'),
    ('TGAA2', '_sce00_c006_0050', 'L_THRUST_3D_START', 3, 'rewrap', None, 'main'),
    ('TGAA2', '_sce01_c104_0030', 'L_THRUST_3D_START', 4, 'rewrap', None, 'main'),
    ('TGAA2', '_sce01_c104_0040', 'L_THRUST_3D_START', 4, 'split', 10, 'main'),
    ('TGAA2', '_sce04_c102_0030', 'L_POINT_START', 4, 'rewrap', None, 'main'),
    ('TGAA1', '_sce04_c307_0010', 'L_TF_START_B', 5, 'split', 10, 'optional'),
]

logf = open(LOG, 'w', encoding='utf-8')


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    logf.write(s + '\n')
    logf.flush()


def state(msg):
    with open(STATE, 'a', encoding='utf-8') as f:
        f.write(msg + '\n')


def esc(s):
    return s.replace('\r\n', '\\r\\n').replace('\t', ' ').replace('\n', '\\n')


def ptok(text):
    """Ordered token list: each tag one token, each whitespace-delimited word run one token."""
    out = []
    for m in re.finditer(r'<[^>]*>|[^<\s]+', text):
        out.append(m.group(0))
    return out


def pw(text, adv):
    """Line widths via the project tool pxwidth (tags stripped, lines stripped)."""
    return [pxwidth.px(l, adv) for l in pxwidth.lines(text)]


def make_new_pages(p0, adv, kind, split_idx, variant):
    lead = bf.LEAD.match(p0).group(0)
    tail = bf.TAIL.search(p0).group(0)
    body = p0[len(lead):len(p0) - len(tail)]
    toks = bf.tokens(body)
    if kind == 'rewrap':
        brk = bf.best_lines(toks, adv)
        assert brk is not None and brk != set(), 'rewrap impossible'
        return [lead + bf.join(toks, brk) + tail]
    a, b = toks[:split_idx], toks[split_idx:]
    ba, bb = bf.best_lines(a, adv), bf.best_lines(b, adv)
    assert ba is not None and bb is not None
    head_a = lead + bf.join(a, ba)
    e025 = (bf.E025.findall(head_a) or [''])[-1]
    emph = bf.EMPH.findall(head_a)
    carry = emph[-1] if emph and emph[-1] != '<E005>' else ''
    e008 = '<E008>' if '<E008>' in lead else ''
    e521 = ''.join(re.findall(r'<E521[^>]*>', lead)) if variant else ''
    e346 = '<E346>' if (variant and '<E346>' in lead) else ''
    page_a = head_a + '<E023>'
    page_b = '\r\n' + e521 + e025 + e346 + e008 + carry + bf.join(b, bb) + tail
    return [page_a, page_b]


def check_tokens(old_entry, new_entry, allowed_extra):
    """difflib on ordered tokens: only inserts, and only of allowed tags. Returns inserted list."""
    a, b = ptok(old_entry), ptok(new_entry)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    ins = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            continue
        assert op == 'insert', ('non-insert opcode', op, a[i1:i2], b[j1:j2])
        ins.extend(b[j1:j2])
    assert not (set(ins) - set(allowed_extra)), ('unexpected inserted tokens', ins)
    return ins


def tagcount(s):
    return collections.Counter(TAGRE.findall(s))


def main():
    A = cands.advs()
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    open(STATE, 'w', encoding='utf-8').write(
        '# STATE (v19n text staging)\nsources: TGAA1-base-3.3.14.cia, TGAA2-base-1.0.28.cia (Final\\_CURRENT), extracted to '
        + J + '\\trees\n')
    rows = []
    summary = []
    for (g, f, lab, idx, kind, sidx, group) in PLAN:
        adv = A[g]
        src = cands.path(g, f)
        blob = open(src, 'rb').read()
        doc = parse_gmd_bytes(blob)
        assert bf_build(doc) == blob, 'null round-trip failed ' + src
        ent = doc['entries'][idx]
        assert ent['label'] == lab, (ent['label'], lab)
        assert [e['label'] for e in doc['entries']].count(lab) == 1
        old_text = ent['text']
        pages = old_text.split('<PAGE>')
        p0 = pages[0]
        assert group == 'optional' or '<E293' in old_text
        old_w = pw(p0, adv)
        assert old_w == [bubble.px(l, adv) for l in bubble.page_lines(p0)], 'pxwidth vs bubble.px disagree'
        say('=' * 70)
        say(g, f, lab, 'idx', idx, kind, 'set', group, 'shipped sha256', hashlib.sha256(blob).hexdigest()[:16], 'bytes', len(blob))
        say('  old page0 widths (pxwidth):', old_w)
        variants = [(False, '')] + ([(True, '_variant_spec_literal')] if kind == 'split' else [])
        for variant, vdir in variants:
            newpages = make_new_pages(p0, adv, kind, sidx, variant)
            new_text = '<PAGE>'.join(newpages + pages[1:])
            # (a) words identical
            wo = ''.join(TAGRE.sub('', old_text).split())
            wn = ''.join(TAGRE.sub('', new_text).split())
            assert wo == wn, 'WORDS DIFFER'
            wo2 = TAGRE.sub('', old_text).split()
            wn2 = TAGRE.sub('', new_text).split()
            assert wo2 == wn2, 'WORD SEQUENCE DIFFERS'
            # (b) tags identical except the inserted ones (ordered diff + multiset delta)
            lead = bf.LEAD.match(p0).group(0)
            e521s = re.findall(r'<E521[^>]*>', lead)
            allowed = ['<E023>', '<PAGE>', '<E008>', '<E007>', '<E006>'] + bf.E025.findall(lead) + bf.E025.findall(p0)
            if variant:
                allowed += e521s + ['<E346>']
            ins = check_tokens(old_text, new_text, allowed)
            delta = tagcount(new_text) - tagcount(old_text)
            assert not (tagcount(old_text) - tagcount(new_text)), 'a tag was lost'
            if kind == 'rewrap':
                assert not ins and not delta, ('rewrap must not change any tag', ins, delta)
            else:
                assert delta['<E023>'] == 1 and delta['<PAGE>'] == 1
            # (c) widths
            new_w = [pw(p, adv) for p in newpages]
            for p in newpages:
                assert pw(p, adv) == [bubble.px(l, adv) for l in bubble.page_lines(p)]
                nl = len(pxwidth.lines(p))
                assert nl <= 2, 'page has %d lines' % nl
            assert all(w <= BUDGET for ws in new_w for w in ws), new_w
            # (d) build, byte-level and entry-level comparison against shipped
            doc2 = parse_gmd_bytes(blob)
            doc2['entries'][idx]['text'] = new_text
            nb = bf_build(doc2)
            outdir = os.path.join(OUTROOT, vdir, 'optional' if group == 'optional' else '', g, 'script', '_output')
            outdir = os.path.normpath(outdir)
            os.makedirs(outdir, exist_ok=True)
            outp = os.path.join(outdir, f + '_jpn.gmd')
            open(outp, 'wb').write(nb)
            back = parse_gmd_bytes(open(outp, 'rb').read())
            assert bf_build(back) == nb, 'staged file does not null-round-trip'
            assert len(back['entries']) == len(doc['entries']), 'entry count changed'
            assert back['metadata'] == doc['metadata'], 'metadata changed'
            diffs = [i for i, (x, y) in enumerate(zip(doc['entries'], back['entries']))
                     if (x['label'], x['text'], x['text_hex']) != (y['label'], y['text'], y['text_hex'])]
            assert diffs == [idx], ('entries changed', diffs)
            # raw prefix equality (header + label tables are untouched)
            pre = os.path.commonprefix([blob, nb])
            say('  [%s] -> %s' % ('variant' if variant else 'main', outp))
            say('    words identical: True (%d words); ordered-token diff = inserts only: %s' % (len(wo2), ins))
            say('    tag multiset delta: %s' % dict(delta))
            say('    old widths %s  new widths %s  (all <= %d: True)' % (old_w, new_w, BUDGET))
            say('    entries %d -> %d; changed entry indices: %s (others text/label/hex equal); metadata equal; '
                'shipped bytes %d -> staged %d (common raw prefix %d bytes)' % (len(doc['entries']), len(back['entries']), diffs, len(blob), len(nb), len(pre)))
            say('    re-parse repr entry[%d]: %r' % (idx, back['entries'][idx]['text']))
            rows.append(dict(file='%s/script/_output/%s_jpn.gmd' % (g, f), vdir=vdir or 'main', group=group, idx=idx, label=lab,
                             page=0, old=p0, new='<PAGE>'.join(newpages), ow=old_w, nw=new_w, kind=kind))
            state('- done %s %s %s%s' % (g, f, 'VARIANT ' if variant else '', group))
        summary.append((g, f, lab, kind, old_w, new_w))
    # CHANGES.tsv
    with open(os.path.join(OUTROOT, 'CHANGES.tsv'), 'w', encoding='utf-8', newline='\n') as fo:
        fo.write('\t'.join(['file', 'entry_idx', 'entry', 'page', 'set', 'action', 'old_text', 'new_text', 'old_widths', 'new_widths']) + '\n')
        for r in rows:
            fo.write('\t'.join([r['file'] if r['vdir'] == 'main' else '[variant spec-literal] ' + r['file'], str(r['idx']), r['label'], str(r['page']),
                                r['group'], r['kind'], esc(r['old']), esc(r['new']), str(r['ow']), str(r['nw'])]) + '\n')
    state('- all files done; CHANGES.tsv written')


def bf_build(doc):
    from dgs2tool.gmd import build_gmd_bytes
    return build_gmd_bytes(doc)


if __name__ == '__main__':
    main()
