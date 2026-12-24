# -*- coding: utf-8 -*-
"""Fail the build when the docs name a CIA that no longer exists.

    python check_docs.py            # check
    python check_docs.py --release  # also check the live GitHub release body

Four times in a row a push shipped documentation pointing at deleted or
superseded files: the README's install table, `zip_README.txt`, the v1.0 release
notes, and CONTINUE_HERE.md. Every one had the same cause -- a version number
living in prose that nothing verifies -- and every one was caught by eye, once
after the release had been public for a day.

The release notes case was the damaging one. They told testers the title screen
should read a version that no correct install produces, so a working install
looked like a failed one. Docs that lie about filenames generate false bug
reports, which cost more than the bug would have.

What counts as a defect here: a CIA named in a doc that is neither present in the
build directory nor attached to the release. Names that are historical by
intent -- a superseded build being discussed as history -- go in ALLOW.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROOT = os.environ.get('TGAA_ROOT', os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
BUILDS = os.environ.get('TGAA_BUILDS', os.path.join(ROOT, 'Final', '_new'))
REPO = os.environ.get('TGAA_REPO', 'Akoi89/tgaa-3ds-english-patch')
# The working tree keeps the repo in ROOT/public_repo; a plain clone of the repo
# has README.md and DETAILS.md directly in ROOT (this file is then ROOT/tools).
REPO_DIR = os.path.join(ROOT, 'public_repo')
if not os.path.isdir(REPO_DIR):
    REPO_DIR = ROOT
DOCS = [os.path.join(REPO_DIR, 'README.md'),
        # DETAILS.md took the per-file tables from README.md on 2026-09-07; without it the
        # two README-v1.6.txt release assets read as undocumented.
        os.path.join(REPO_DIR, 'DETAILS.md'),
        os.path.join(ROOT, 'CONTINUE_HERE.md'),
        # The Reddit drafts are gitignored, but they name CIAs and are aimed
        # at a public audience, so they go stale exactly like the README did
        # -- one shipped a filename that had been deleted two builds earlier.
        os.path.join(REPO_DIR, 'reddit_post.md'),
        os.path.join(REPO_DIR, 'reddit_post_3dspiracy.md')]

CIA = re.compile(r'[A-Za-z0-9_.-]+\.cia')
# A doc may legitimately discuss superseded builds -- CONTINUE_HERE.md carries a
# provenance table saying which working tree produced which historical CIA, and
# rewriting those names to current ones would destroy the record rather than fix
# it. Such a region is marked, and skipped:
#     <!-- check_docs: historical -->  ...  <!-- check_docs: end -->
HIST = re.compile(r'<!--\s*check_docs:\s*historical\s*-->.*?'
                  r'(?:<!--\s*check_docs:\s*end\s*-->|\Z)', re.DOTALL)
# Everything after this marker is history (CONTINUE_HERE.md below the current
# section): old build names there are the record, not a defect.
#     <!-- check_docs: historical-below -->
HIST_BELOW = re.compile(r'<!--\s*check_docs:\s*historical-below\s*-->.*\Z', re.DOTALL)


def strip_hist(t):
    return HIST.sub('', HIST_BELOW.sub('', t))

# The Japanese originals the user supplies, and the placeholder in a shell
# example. Neither is ours to ship and neither tracks a version.
ALLOW = {'Base.cia', 'file.cia', 'dlc.cia', 'TGAA1 - Base.cia', 'TGAA2 - Base.cia', 't1.cia', 't2.cia'}


def current():
    """Filenames that actually exist to be installed.

    Recursive, and _CURRENT counts as well as the staged folder: after a release
    _new holds a per-version subfolder rather than loose CIAs, and the released
    builds sit in _CURRENT with the Japanese-voice edition under jpvoice/. Those
    files exist and docs may name them; only a name matching NOTHING is a defect.
    """
    roots = [BUILDS, os.path.join(ROOT, 'Final', '_CURRENT')]
    out = set()
    for r in roots:
        out |= set(os.path.basename(p)
                   for p in glob.glob(os.path.join(r, '**', '*.cia'), recursive=True))
    return out


def release_tag():
    """The tag to check. Hardcoding one meant a stale default silently checked the
    wrong release and invented stale names; ask GitHub for the latest instead."""
    tag = os.environ.get('TGAA_RELEASE_TAG')
    if tag:
        return tag
    try:
        out = subprocess.run(['gh', 'release', 'view', '--repo', REPO, '--json', 'tagName'],
                             capture_output=True, text=True, timeout=60)
        if not out.returncode:
            return json.loads(out.stdout)['tagName']
    except Exception:
        pass
    return None


def released():
    try:
        tag = release_tag()
        if tag is None:
            return None, None
        out = subprocess.run(
            ['gh', 'release', 'view', tag, '--repo', REPO, '--json',
             'assets,body'], capture_output=True, text=True, timeout=60)
        if out.returncode:
            return None, None
        d = json.loads(out.stdout)
        return set(a['name'] for a in d['assets']), d.get('body', '')
    except Exception:
        return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--release', action='store_true',
                    help='also read the live release body (needs gh)')
    a = ap.parse_args()

    # A check that read nothing proves nothing. README.md is the one doc that
    # must exist; the rest (CONTINUE_HERE, the drafts) are working-tree extras.
    if not os.path.exists(DOCS[0]):
        print('  FAIL: %s not found, so no doc was read. Run this from the '
              'working tree, or set TGAA_ROOT to the folder that holds the repo.'
              % DOCS[0])
        return 1

    built = current()
    print('  builds in %s' % os.path.relpath(BUILDS, ROOT))
    for n in sorted(built):
        print('     %s' % n)

    assets, body = (None, None)
    if a.release:
        assets, body = released()
        if assets is None:
            print('  FAIL: --release was asked for but the release could not be '
                  'read (is gh installed and signed in?), so that comparison did not run.')
            return 1
        print('  release %s: %d asset(s)' % (release_tag(), len(assets)))
        if not assets:
            print('  FAIL: the release has no assets, so there is nothing to compare.')
            return 1

    if not built and not assets:
        print('  FAIL: no CIA found under %s or Final\\_CURRENT, and no release '
              'was read (use --release), so there is nothing to compare the '
              'docs against. Set TGAA_BUILDS if the builds live elsewhere.'
              % os.path.relpath(BUILDS, ROOT))
        return 1

    valid = set(built) | (assets or set())
    bad = 0
    compared = 0

    sources = [(p, open(p, encoding='utf-8').read()) for p in DOCS
               if os.path.exists(p)]
    if body:
        sources.append(('<live release body>', body))

    for path, text in sources:
        names = sorted(set(CIA.findall(strip_hist(text))) - ALLOW)
        stale = [n for n in names if n not in valid]
        compared += len(names)
        label = path if path.startswith('<') else os.path.relpath(path, ROOT)
        print('\n  %s : %d CIA name(s), %d stale' % (label, len(names), len(stale)))
        if path == DOCS[0] and not names:
            print('     FAIL  README names no CIA, so it was not checked')
            bad += 1
        for n in stale:
            print('     STALE  %s' % n)
            bad += 1

    # THE CHECK THAT MATTERS: the release serving an OLDER build than the one
    # sitting in the build directory. Every name can be individually valid --
    # the README honestly documents a real asset -- while the combination hands
    # testers new base + old DLC. That is the live defect this whole gate exists
    # for, and name-matching alone cannot see it.
    if a.release:
        part = re.compile(r'(TGAA[12]-(?:base|DLC))-(\d+)\.(\d+)\.(\d+)(-[A-Za-z0-9-]+)?\.cia')
        def key(n):
            m = part.match(n)
            return (m.group(1), m.group(5) or '') if m else None
        def ver(n):
            m = part.match(n)
            return tuple(int(m.group(i)) for i in (2, 3, 4)) if m else ()
        shipped = {}
        for n in assets:
            k = key(n)
            if k and ver(n) > ver(shipped.get(k, n)) or (k and k not in shipped):
                shipped[k] = n
        pairs = 0
        for n in sorted(built):
            k = key(n)
            if k and k in shipped:
                pairs += 1
                if ver(n) > ver(shipped[k]):
                    print('     SUPERSEDED  release serves %s but %s is built'
                          % (shipped[k], n))
                    bad += 1
        if not pairs:
            print('     FAIL  %s, so the older-build check did not run'
                  % ('the release has no versioned CIA to compare' if not shipped
                     else 'no built CIA matches a versioned CIA in the release'))
            bad += 1

    # the other direction: something shipped that no doc tells anyone about
    if assets:
        doc_text = ' '.join(strip_hist(t) for _, t in sources)
        missing = [n for n in sorted(assets) if n not in doc_text]
        for n in missing:
            print('     UNDOCUMENTED (attached to the release, named in no doc)  %s' % n)
            bad += 1

    if not bad and not compared:
        print('\n  FAIL: no CIA name was found in any doc, so nothing was compared.')
        return 1
    print('\n  %s' % ('FAIL: %d problem(s)' % bad if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
