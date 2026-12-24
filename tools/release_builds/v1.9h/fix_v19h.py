# -*- coding: utf-8 -*-
"""v1.9h fix (SPEC _gaps/SPEC_v19h.md). Reads FRESH extractions of the shipped v1.9g CIAs and writes ONLY the changed
gmds to fix_<title>/<contentN>/<rel>.

Fix 1: for every cntr_lines.tsv row of TGAA1 base / TGAA1 DLC / TGAA2 DLC except the documented exclusion
(sce07_c006_0000 L_EVENT_1 p14), insert <E042><CNTR> at the START of each listed line (right after its CRLF, before
any other tag). Before each insertion the Japanese page with the same last <E800 n> must centre every visible line;
otherwise the page is REFUSED (logged, not changed). Stranded mid-line <CNTR> tags are left alone.
Fix 2: TGAA1 DLC sce07_c013_0000 L_START p35 page B head <E025 3> -> <E025 4>.

Every edit asserts the page is what the finder saw; the gmd writer must round-trip every touched file first.

    python -B fix_v19h.py            -> fix_t1upd/, fix_t1dlc/, fix_t2dlc/, fix_v19h_log.txt
"""
import glob, os, re, shutil, sys
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/dlc_icons/tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8')
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes

G = os.environ['TGAA_ROOT']
W = G + '/Final/_new/v1.9h_work'
T = G + '/jpvoice/_trees/'
TITLES = {
    'TGAA1 base': dict(fresh=W + '/fresh_t1upd', out=W + '/fix_t1upd', jp=[T + 'TGAA1_jp_upd', T + 'TGAA1_jp_cart']),
    'TGAA1 DLC': dict(fresh=W + '/fresh_t1dlc', out=W + '/fix_t1dlc', jp=[T + 'TGAA1_jp_dlc']),
    'TGAA2 DLC': dict(fresh=W + '/fresh_t2dlc', out=W + '/fix_t2dlc', jp=[T + 'TGAA2_jp_dlc']),
}
EXCLUDE = ('TGAA1 DLC', 'sce07_c006_0000_jpn.gmd', 'L_EVENT_1', 'p14')
HEADLINE = ('TGAA1 DLC', 'sce07_c013_0000_jpn.gmd', 'L_START', 35)
INS = '<E042><CNTR>'
VIS = re.compile(r'[^<>\s](?![^<]*>)')
VIS_JP = re.compile(r'[^<>\s\u3000](?![^<]*>)')
TAG = re.compile(r'<[^>]*>')
E800 = re.compile(r'<E800 (\d+)>')
E041 = re.compile(r'<E041 [^>]*>')


def find(root, base):
    hits = glob.glob(os.path.join(root, '**', base), recursive=True)
    assert len(hits) <= 1, hits
    return hits[0] if hits else None


def seg_start(p):
    ms = list(E041.finditer(p))
    return ms[-1].end() if ms else 0


def last_e800(pages, i):
    for k in range(i, -1, -1):
        m = E800.findall(pages[k])
        if m:
            return m[-1]
    return None


def jp_verdict(roots, base, label, n):
    """Japanese page(s) whose last <E800> is n: does it centre every visible line?"""
    for r in roots:
        jf = find(r, base)
        if not jf:
            continue
        hits = []
        for e in parse_gmd_bytes(open(jf, 'rb').read())['entries']:
            for j, jp in enumerate(e['text'].split('<PAGE>')):
                m = E800.findall(jp)
                if m and m[-1] == n:
                    hits.append((e['label'], j, jp))
        if not hits:
            continue
        same = [h for h in hits if h[0] == label] or hits
        lab, j, jp = same[0]
        seg = jp[seg_start(jp):]
        vis = [ln for ln in seg.split('\r\n') if VIS_JP.search(ln)]
        cen = [ln for ln in vis if '<CNTR>' in ln]
        forms = []
        for ln in vis:
            lead = ln[:VIS_JP.search(ln).start()]
            forms.append('E042+CNTR' if ('<E042>' in lead and '<CNTR>' in lead) else ('CNTR' if '<CNTR>' in lead else 'none'))
        ok = '<CNTR>' in seg and len(cen) == len(vis) and len(vis) > 0
        return ok, '%s %s p%d: %d visible lines, %d carry CNTR, line starts %s' % (
            os.path.relpath(jf, G), lab, j, len(vis), len(cen), forms)
    return False, 'no Japanese page with last E800 %s' % n


def main():
    rows = []
    for line in open(G + '/_gaps/cntr_lines.tsv', encoding='utf-8'):
        c = line.rstrip('\n').split('\t')
        if c[0] in TITLES:
            rows.append(tuple(c))
    assert len(rows) == 30, len(rows)
    jobs = {}
    log, refused, excluded = [], [], []
    for title, base, label, p, lost in rows:
        if (title, base, label, p) == EXCLUDE:
            excluded.append((title, base, label, p, lost))
            continue
        jobs.setdefault((title, base), []).append(('cntr', label, int(p[1:]), lost))
    jobs.setdefault(HEADLINE[:2], []).append(('speed', HEADLINE[2], HEADLINE[3], None))

    for title in TITLES:
        if os.path.isdir(TITLES[title]['out']):
            shutil.rmtree(TITLES[title]['out'])
    n_lines = {t: 0 for t in TITLES}
    files_written = {t: [] for t in TITLES}
    for (title, base), js in sorted(jobs.items()):
        cfg = TITLES[title]
        src = find(cfg['fresh'], base)
        assert src, (title, base)
        rel = os.path.relpath(src, cfg['fresh'])
        raw = open(src, 'rb').read()
        g = parse_gmd_bytes(raw)
        assert build_gmd_bytes(g) == raw, 'gmd writer does not round-trip %s' % rel
        ents = {e['label']: e for e in g['entries']}
        assert len(ents) == len(g['entries']), 'duplicate labels in %s' % rel
        changed = False
        for kind, label, i, lost in js:
            e = ents[label]
            pages = e['text'].split('<PAGE>')
            page = pages[i]
            if kind == 'speed':
                old = '\r\n<E041 21 14><E025 3>IS THE CULPRIT'
                assert page.startswith(old), (rel, label, i, page[:60])
                new = '\r\n<E041 21 14><E025 4>IS THE CULPRIT' + page[len(old):]
                assert '<E800' not in page and re.findall(r'<E025 [0-9.]+>', page) == ['<E025 3>', '<E025 8>', '<E025 3>']
                pages[i] = new
                e['text'] = '<PAGE>'.join(pages)
                changed = True
                log.append('SPEED\t%s\t%s\t%s\tp%d\t%r -> %r' % (title, rel, label, i, page[:40], new[:40]))
                continue
            s0 = seg_start(page)
            seg = page[s0:]
            lines = seg.split('\r\n')
            idx = [k for k, ln in enumerate(lines) if VIS.search(ln) and '<CNTR>' not in ln]
            got = ' | '.join(TAG.sub('', lines[k]).strip()[:50] for k in idx)
            assert got == lost, (rel, label, i, got, lost)
            assert all(k > 0 for k in idx), (rel, label, i, 'first line of the segment has no CNTR')
            n = last_e800(pages, i)
            ok, why = jp_verdict(cfg['jp'], base, label, n)
            if not ok:
                refused.append('%s\t%s\t%s\tp%d\t%s\t%s' % (title, rel, label, i, lost, why))
                continue
            for k in idx:
                lines[k] = INS + lines[k]
            new = page[:s0] + '\r\n'.join(lines)
            # proof: only the inserted tag, only at line starts
            assert new.replace('\r\n' + INS, '\r\n') == page or new.count(INS) - page.count(INS) == len(idx)
            assert TAG.sub('', new) == TAG.sub('', page)
            pages[i] = new
            e['text'] = '<PAGE>'.join(pages)
            changed = True
            n_lines[title] += len(idx)
            for k in idx:
                log.append('CNTR\t%s\t%s\t%s\tp%d\tline %d\tE800 %s\t%s\tJP: %s' % (
                    title, rel, label, i, k + 1, n, TAG.sub('', lines[k]).strip()[:50], why))
        if changed:
            out = os.path.join(cfg['out'], rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(build_gmd_bytes(g))
            files_written[title].append(rel.replace(os.sep, '/'))

    out = []
    out.extend(log)
    out.append('## lines fixed: %s, total %d' % (n_lines, sum(n_lines.values())))
    out.append('## gmds written: %s' % {t: len(v) for t, v in files_written.items()})
    for t, v in files_written.items():
        for r in v:
            out.append('   %s\t%s' % (t, r))
    out.append('## refused (Japanese does not centre): %d' % len(refused))
    out.extend('   ' + r for r in refused)
    out.append('## excluded by spec: %s' % excluded)
    open(W + '/fix_v19h_log.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('\n'.join(out))


if __name__ == '__main__':
    main()
