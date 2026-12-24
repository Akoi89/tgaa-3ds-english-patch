# -*- coding: utf-8 -*-
"""STAGED BUILD: TGAA1 DLC 1.0.15 = 1.0.12 + Capcom's wording restored in issues 1-8.

    python build_dlc_1015.py

STAGED, NOT RELEASED. TMD 3.0.15. Supersedes 1.0.13 and 1.0.14, BOTH DELETED.
1.0.14 shipped two titles that COLLIDED with the speaker icon on screen; this
build is the correction. See SAFE_AT_11 below.

WHAT IT DOES, on top of 1.0.13's two gallery fixes (duplicate composer removed,
over-wide titles wrapped in <SIZE 11>):

  RESTORES CAPCOM'S OWN ENGLISH where the DLC had drifted from it. Checked every
  BGM TITLE / CONTENT / COMMENT in issues 1-8 against Chronicles'
  special_contents_music_eng.gmd, mapped by the port script's own index scheme
  (issue N local 1-6 -> official 5+(N-1)*6+local-1; local 7 -> 52+N):

      CONTENT   60 of 60 already match Capcom. Untouched.
      COMMENT    4 of 60 differ -> restored
      TITLE      7 of 60 differ -> restored

  All 7 differing titles were SHORTER than Capcom's: an earlier pass had cut words
  out of them to fit the 263px name plate. Shrinking the type is preferred (decided
  2026-09-20), so the cuts are undone and the size
  tag does the work instead.

  Of the 4 comments, 2 differ only by a single space and 2 are the port script's
  COMMENT_OVERRIDES. Length was NOT why those two were overridden -- Capcom's full
  text wraps to 6 and 5 lines against a panel that holds 7 -- so they are restored
  too. If they were overridden for a translation reason nobody wrote down, this
  undoes that; it is called out in the report.

  ISSUE 0 (the Special Issue) IS EXCLUDED. It does not exist in Chronicles (checked
  2026-09-20), so there is nothing to compare it against. The port script maps it
  onto Chronicles BGM1-4, which is why an automated check calls it a clean match;
  do not trust that.

  Comments are re-wrapped to 344px, the widest line the shipped build already uses
  in that panel, joined with CRLF as the game stores them. Only the 11 differing
  fields are touched; every other entry stays byte-identical.

TWO TITLES CANNOT FIT EVEN AT <SIZE 11> and are handled explicitly -- see
OVERSIZE below. Everything else clears the plate.
"""
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'testimony_pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                             # noqa: E402
from dgs2tool.arc import parse_arc                              # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes       # noqa: E402
import pxwidth                                                  # noqa: E402

TOOL = os.path.join(ROOT, '3dstool', '3dstool.exe')
SHELL = os.path.join(ROOT, 'Final', '_CURRENT', 'TGAA1-EN-DLC-v1.8a.cia')
FONT = os.path.join(ROOT, 'testimony_pipeline', '_probe', '_tgaa1_base_font00.gfd')
CHRON = os.path.join(ROOT, 'TGAAC Steam', 'nativeDX11x64', 'archive', 'special_cmn_eng.arc')
SCRATCH = os.path.join(os.environ['TGAA_WORK'], 'dlc_1015')
STAGE = os.path.join(ROOT, 'Final', '_staged', 'TGAA1-DLC-1.0.15-gallery')
OUT = os.path.join(STAGE, 'TGAA1-DLC-1.0.15.cia')
VERSION = '3.0.15'

PLATE = 263          # usable name-plate width; the speaker icon sits inside it
COMMENT_W = 344      # widest comment line the shipped build already uses
SIZE_RATIO = 9.8 / 12.5   # measured px-per-char at SIZE 11 against normal

# SIZE 11 IS ONLY PROVEN TO ABOUT 244 MODELLED PX, NOT TO 263.
# Corrected 2026-09-20 after a build shipped two titles that COLLIDED on screen.
# The rig proved SIZE 11 on a 311px title, which models to 311*0.784 = 244, and it
# cleared the icon. Restored titles at 332-333px model to 260-261 -- only 2px under
# the 263 plate -- and on screen their last character was drawn OVER the icon.
# So the true limit sits between 244 (clears) and 260 (collides), and a 2px modelled
# margin is no margin: the ratio itself is an estimate from a screenshot.
SAFE_AT_11 = 245     # modelled px; above this, SIZE 11 is NOT trustworthy
# Anything wider drops to SIZE 10. Its ratio has NEVER been measured on the rig --
# this build exists to put it on screen. 0.72 is an extrapolation, not a measurement.
SMALLER_SIZE = 10
RATIO_10 = 0.72
OVERSIZE = set()     # nothing is exempt any more; every title gets Capcom's wording


def size_for(px_normal):
    """Smallest tag that models comfortably inside the plate, or None if it fits bare."""
    if px_normal <= PLATE:
        return None
    if px_normal * SIZE_RATIO <= SAFE_AT_11:
        return 11
    return SMALLER_SIZE

TAG = re.compile(r'<[^<>]*>')
WS = re.compile(r'\s+')
SUF = re.compile(r"\s*[-‐-―－]\s*(?:Kitagawa|Maeba|Sando)\s*$")


def norm(t):
    return WS.sub(' ', TAG.sub('', t or '').replace('\r', ' ')).strip()


def visible(t):
    return TAG.sub('', t or '').replace('\r', '').strip()


def english(s):
    return any(ord(c) < 128 and c.isalpha() for c in s)


def wrap(s, adv, limit):
    out, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w).strip()
        if cur and pxwidth.px(t, adv) > limit:
            out.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        out.append(cur)
    return out


def official(issue, local):
    if local <= 6:
        return 5 + (issue - 1) * 6 + local - 1
    if local == 7:
        return 52 + issue
    return None


def extract(cia_path, dest):
    os.makedirs(dest, exist_ok=True)
    for i, blob in enumerate(Cia(cia_path).contents):
        app = os.path.join(dest, '_a%d.app' % i)
        open(app, 'wb').write(bytes(blob))
        romfs = os.path.join(dest, '_r%d.romfs' % i)
        tree = os.path.join(dest, 'content%d' % i)
        hdr = os.path.join(dest, '_h%d.bin' % i)
        if subprocess.call([TOOL, '-xtf', 'cfa', app, '--header', hdr, '--romfs', romfs],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL):
            os.remove(app)
            continue
        subprocess.call([TOOL, '-xtf', 'romfs', romfs, '--romfs-dir', tree],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.remove(app)
        os.remove(romfs)
    return dest


def digests(root):
    out = {}
    for p in glob.glob(os.path.join(root, '**', '*'), recursive=True):
        if os.path.isfile(p) and not os.path.basename(p).startswith('_'):
            out[os.path.relpath(p, root).replace('\\', '/')] = \
                hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return out


def main():
    shutil.rmtree(SCRATCH, ignore_errors=True)
    os.makedirs(STAGE, exist_ok=True)
    base = extract(SHELL, os.path.join(SCRATCH, 'base'))
    adv = pxwidth.advances(FONT)

    blob = [e.data for e in parse_arc(open(CHRON, 'rb').read())['entries']
            if 'special_contents_music' in e.name][0]
    CH = {e['label']: norm(e['text']) for e in parse_gmd_bytes(blob)['entries']}

    restored_t = restored_c = skipped = 0
    n_comment = n_title = 0
    touched, notes = [], []
    import collections
    sizes_used = collections.Counter()

    for path in sorted(glob.glob(os.path.join(base, 'content*', 'msg', 'aoc*.gmd'))):
        name = os.path.basename(path)
        stem = name[:5]
        issue = int(name[3:5])
        doc = parse_gmd_bytes(open(path, 'rb').read())
        ents = {e['label']: e for e in doc['entries']}
        hit = False

        # --- restore Capcom's wording, issues 1-8 only ---
        if 1 <= issue <= 8:
            for local in range(1, 9):
                oi = official(issue, local)
                if oi is None:
                    continue
                for fld in ('TITLE', 'CONTENT', 'COMMENT'):
                    e = ents.get('BGM%d_%s' % (local, fld))
                    if e is None:
                        continue
                    ours = norm(e['text'])
                    if not ours or ours == 'Unused':
                        continue
                    theirs = CH.get('BGM%d_%s' % (oi, fld))
                    if not theirs:
                        continue
                    theirs = SUF.sub('', theirs).rstrip()
                    # COMPARE BOTH SIDES DE-ATTRIBUTED. Our text still carries its
                    # trailing "- <Name>" at this point (the strip happens later), so
                    # comparing it raw against Capcom's de-attributed text makes every
                    # one of the 52 attributed comments look different. 1.0.14 did
                    # exactly that and needlessly RE-WRAPPED 48 comments, replacing
                    # Capcom's own line breaks with this script's greedy wrapper.
                    # Only a genuine WORDING difference should trigger a restore.
                    if SUF.sub('', ours).rstrip() == theirs:
                        continue
                    if fld == 'TITLE' and (stem, local) in OVERSIZE:
                        skipped += 1
                        notes.append('%s BGM%d_TITLE left shortened (Capcom is %d px)'
                                     % (stem, local, pxwidth.px(theirs, adv)))
                        continue
                    if fld == 'TITLE':
                        e['text'] = theirs
                        restored_t += 1
                    else:
                        e['text'] = '\r\n'.join(wrap(theirs, adv, COMMENT_W))
                        restored_c += 1
                    hit = True

        # --- the two 1.0.13 fixes ---
        for e in doc['entries']:
            label = e.get('label') or ''
            text = e.get('text') or ''
            if label.endswith('_COMMENT'):
                fixed = SUF.sub('', text).rstrip()
                if fixed != text and visible(fixed):
                    e['text'] = fixed
                    n_comment += 1
                    hit = True
            elif label.endswith('_TITLE'):
                v = visible(text)
                if v and '\n' not in v and english(v) and '<SIZE' not in text:
                    sz = size_for(pxwidth.px(v, adv))
                    if sz is not None:
                        e['text'] = '<SIZE %d>%s</SIZE>' % (sz, text)
                        sizes_used[sz] += 1
                        n_title += 1
                        hit = True

        if hit:
            open(path, 'wb').write(build_gmd_bytes(doc))
            touched.append(os.path.relpath(path, base).replace('\\', '/'))

    print('Capcom wording restored : %d titles, %d comments' % (restored_t, restored_c))
    print('left shortened on purpose: %d' % skipped)
    for n in notes:
        print('   %s' % n)
    print('attribution stripped     : %d comments' % n_comment)
    print('size tags applied        : %d titles  %s'
          % (n_title, dict(sorted(sizes_used.items()))))

    contents = sorted({int(t.split('/')[0][7:]) for t in touched})
    args = [sys.executable, os.path.join(ROOT, 'testimony_pipeline', 'build.py'),
            SHELL, OUT, VERSION]
    args += ['%d=%s' % (i, os.path.join(base, 'content%d' % i)) for i in contents]
    print('\nbuilding contents %s' % contents)
    r = subprocess.run(args, capture_output=True, text=True)
    print(r.stdout[-500:])
    if r.returncode:
        print(r.stderr[-800:])
        raise SystemExit('build.py failed')

    after_dir = extract(OUT, os.path.join(SCRATCH, 'after'))
    after = digests(after_dir)
    shipped = digests(extract(SHELL, os.path.join(SCRATCH, 'shipped_check')))
    diff = sorted(k for k in set(shipped) | set(after) if shipped.get(k) != after.get(k))
    only_ours = diff == sorted(touched)

    dup = unsized = drift = toolong = 0
    for f in glob.glob(os.path.join(after_dir, 'content*', 'msg', 'aoc*.gmd')):
        nm = os.path.basename(f)
        iss = int(nm[3:5])
        d = {e['label']: e for e in parse_gmd_bytes(open(f, 'rb').read())['entries']}
        for n in range(1, 9):
            c, m = d.get('BGM%d_COMPOSER' % n), d.get('BGM%d_COMMENT' % n)
            if c is not None and m is not None:
                cv, mv = visible(c['text']), visible(m['text'])
                if cv and cv in mv:
                    dup += 1
            if 1 <= iss <= 8:
                oi = official(iss, n)
                for fld in ('TITLE', 'CONTENT', 'COMMENT'):
                    e = d.get('BGM%d_%s' % (n, fld))
                    if e is None or oi is None:
                        continue
                    ours = norm(e['text'])
                    th = CH.get('BGM%d_%s' % (oi, fld))
                    if not ours or ours == 'Unused' or not th:
                        continue
                    if ours != SUF.sub('', th).rstrip() and not (
                            fld == 'TITLE' and (nm[:5], n) in OVERSIZE):
                        drift += 1
        for lab, e in d.items():
            if lab.endswith('_TITLE'):
                t = e['text'] or ''
                v = visible(t)
                if (v and '\n' not in v and english(v) and '<SIZE' not in t
                        and pxwidth.px(v, adv) > PLATE):
                    unsized += 1
            if lab.endswith('_COMMENT'):
                ls = [l for l in visible(e['text']).split('\n') if l.strip()]
                if len(ls) > 7:
                    toolong += 1

    print('\nVERIFICATION OF THE BUILT CIA')
    print('  files differing from shipped   : %d (expected %d)' % (len(diff), len(touched)))
    print('  ONLY our files differ          : %s' % only_ours)
    print('  composer still printed twice   : %d  (must be 0)' % dup)
    print('  over-plate titles unwrapped    : %d  (must be 0)' % unsized)
    print('  comments over 7 lines          : %d  (must be 0)' % toolong)
    print('  fields still off Capcom (1-8)  : %d  (must be 0; OVERSIZE is empty)'
          % drift)
    good = only_ours and dup == 0 and unsized == 0 and drift == 0 and toolong == 0
    print('  RESULT: %s' % ('GOOD, staged' if good else 'FAILED -- do not use'))
    print('\nSTAGED AT: %s' % OUT)
    if os.path.exists(OUT):
        print('sha256: %s' % hashlib.sha256(open(OUT, 'rb').read()).hexdigest())
    print('NOT released, NOT promoted, no xdelta built.')
    shutil.rmtree(SCRATCH, ignore_errors=True)
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main())
