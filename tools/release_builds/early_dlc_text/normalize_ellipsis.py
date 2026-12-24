# -*- coding: utf-8 -*-
"""Align the DLC's mid-sentence ellipsis spacing with Capcom's own convention.

    python testimony_pipeline/normalize_ellipsis.py            # dry run
    python testimony_pipeline/normalize_ellipsis.py --apply

THE RULE, derived from Capcom's shipped English rather than assumed.

Measured over the TGAA2 base game's script (Capcom's official localisation),
counting mid-sentence ellipses -- `<lower|,;!?>...<letter>` -- inside ONE
rendered line:

    next letter lowercase   2654 no-space / 14 spaced   -> 99% no-space
    next letter uppercase    475 no-space / 566 spaced  -> 46/54, no rule

So Capcom has a near-absolute convention only where the sentence CONTINUES past
the ellipsis. Where a new sentence starts after it, they are genuinely split and
exercising judgement, and we leave those alone. Our DLC ran 72% no-space in the
continuing case: 31 sites out of 111 disagree with a 99% rule.

WHY NOT JUST FIX ALL 31. Capcom's own 14 exceptions are not noise -- every one is
a pause before a reveal ("was of course... the two hundred pounds!", "The defence
asserts... that the defendant's"). Several of our 31 are the same device. So the
decision is made PER FOLLOWING WORD, against Capcom's usage of that same word:

    fix   Capcom writes >=90% no-space before this word, with >=5 instances
    keep  anything else, INCLUDING every word Capcom never places after an
          ellipsis -- those are the content nouns that make a reveal beat
          ("...sulphur, of course.", "...arsenic.", "...herbal tea.") and there
          is no evidence to overrule the writer there.

The kept sites are printed as a review list; they are an editorial call, not a
defect. Nothing else in the text is touched.

Idempotent and purely textual: safe to re-run after a re-wrap.
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'dlc_story_audit'))
import gmdwalk
import tag_align
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DLC = os.path.join(ROOT, 'dlc_story_audit', 'tgaa2', 'dlc', 'idx2_105_dir')
BASE = os.path.join(ROOT, 'dlc_story_audit', 'tgaa2', 'romfs_1012_dir')
TAG = re.compile(r'<[^<>]*>')
SITE = re.compile(r"(?<=[a-z,;!?])\.\.\.( ?)(?=[a-z])")
MIN_N, MIN_RATE = 5, 0.90
CRLF = chr(13) + chr(10)


def capcom_usage(root):
    """{following word: (no_space, spaced)} over Capcom's shipped script."""
    counts = {}
    for key, entries in gmdwalk.gmds(root).items():
        if 'script' not in key:
            continue
        for text in entries.values():
            for page in re.split(r'<PAGE>|<E104>', text):
                for line in re.split(r'\r\n|\n', TAG.sub('', page)):
                    line = line.strip()
                    if not line:
                        continue
                    for m in SITE.finditer(line):
                        w = re.match(r"[a-z']+", line[m.end():]).group(0)
                        ns, sp = counts.get(w, (0, 0))
                        counts[w] = (ns + (0 if m.group(1) else 1), sp + (1 if m.group(1) else 0))
    return counts


def approved(counts):
    return {w for w, (ns, sp) in counts.items()
            if ns + sp >= MIN_N and ns / (ns + sp) >= MIN_RATE}


def fix_segment(seg, ok, kept, where):
    """One rendered line. All-or-nothing: if any site in this line has no Capcom
    evidence, the whole line is left alone and reported. Mixing the two forms
    inside one line ("It is...um... serial murder!") reads worse than either
    form applied consistently, so a line is never half-normalised."""
    sites = [(m, re.match(r"[a-z']+", seg[m.end():]).group(0))
             for m in SITE.finditer(seg) if m.group(1)]
    if not sites:
        return seg, 0
    unknown = [(m, w) for m, w in sites if w not in ok]
    if unknown:
        for m, w in unknown:
            kept.append((where[0], where[1], w,
                         seg[max(0, m.start() - 34):m.start() + 36].replace(CRLF, ' ')))
        return seg, 0
    out, last = [], 0
    for m, _w in sites:
        out.append(seg[last:m.start()] + '...')
        last = m.end()
    out.append(seg[last:])
    return ''.join(out), len(sites)


def fix_run(run, ok, kept, where):
    """Split the run into rendered lines and normalise each independently."""
    parts = re.split('(' + CRLF + ')', run)
    total = 0
    for i, seg in enumerate(parts):
        if seg == CRLF:
            continue
        parts[i], n = fix_segment(seg, ok, kept, where)
        total += n
    return ''.join(parts), total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    ok = approved(capcom_usage(BASE))
    changed_files, n_fixed, kept = 0, 0, []

    for path in sorted(glob.glob(os.path.join(DLC, 'script', '*.gmd'))):
        raw = open(path, 'rb').read()
        g = parse_gmd_bytes(raw)
        dirty = False
        for e in g['entries']:
            tokens = tag_align.tokenize(e['text'])
            new = []
            for kind, s in tokens:
                if kind == 'text':
                    s, n = fix_run(s, ok, kept, (os.path.basename(path), e['label']))
                    if n:
                        n_fixed += n
                        dirty = True
                new.append(s)
            e['text'] = ''.join(new)
        if dirty:
            changed_files += 1
            if args.apply:
                open(path, 'wb').write(build_gmd_bytes(g))

    print('approved following-words (Capcom >=%d%% no-space, n>=%d): %s'
          % (MIN_RATE * 100, MIN_N, ' '.join(sorted(ok)[:40])))
    print()
    print('%s %d sites in %d files' % ('APPLIED' if args.apply else 'WOULD FIX', n_fixed, changed_files))
    print()
    print('KEPT for review -- %d sites, no Capcom evidence (whole line left alone)' % len(kept))
    for f, lbl, w, ctx in kept:
        print('   %-24s %-20s %-12s %s' % (f.replace('_jpn.gmd', ''), lbl, w, ctx))
    if not args.apply:
        print('\n(dry run -- nothing written; pass --apply)')


if __name__ == '__main__':
    main()
