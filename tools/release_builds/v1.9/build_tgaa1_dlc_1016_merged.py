# -*- coding: utf-8 -*-
"""TGAA1-EN-DLC-1.0.16.cia + TGAA1-DLC-1.0.16.cia = released TGAA1-EN-DLC-v1.8a.cia /
TGAA1-DLC-1.0.12.cia + the MERGED romfs from
model_tests/_merge/TGAA1-DLC-1.0.16-realigned/content<2..10> (text/art fixes,
realigned by realign_mca.py; see
model_tests/_merge/TGAA1-DLC-1.0.16-tree_CHANGES.txt for the 20 source files).
LOCAL STAGING, NOT A RELEASE. Copy of build_tgaa1_dlc_1013_realign.py, same
"both flavours from one tree" structure, pointed at the merged input.

    python -B dlc_story_audit/build_tgaa1_dlc_1016_merged.py
    MERGE_OUT_ROOT=<dir> python -B dlc_story_audit/build_tgaa1_dlc_1016_merged.py   (scratch output)

CONTENTS 2-10 CHANGED: the 20 text/art files (all under content2-10) plus the
42 streams realign_mca.py touched (also all under content2-10, verified: same
index set). Contents 0, 1, 11-15 are untouched, left as the shell's own bytes.

VERSION: TMD (3, 0, 16) does not fit -- title-version micro is 4 bits, max 15
(cia.py's write() enforces it: SystemExit, no file written). Current shipped TMD is
(3, 0, 12); applying the same carry rule already used for TGAA2
base's identical 15->16 jump (3.0.15 -> 3.1.0), the correct TMD here is
(3, 1, 0). Filename and cover stamp still say 1.0.16 (decided
2026-09-23). NAMING: same deviation as 1013's script -- the plain flavour's
released name carries a whole-release tag ("-v1.8a") this local build has no
equivalent for, so both outputs use the DLC's own numeric scheme.

NOT DONE: nothing -- unlike the 1013 rebuild, THIS build's cover IS re-stamped
("DLC 1.0.16"), because it comes from the merged input tree itself (its
content2/tex/aoc00_magazine_BM_NOMIP_HQ.tex), not from a separate
re-render step here that would conflict with romfs-fidelity to the input tree.

2026-09-23 UPDATE (voice recitals): SRC_ROOT switched to
model_tests/_merge/TGAA1-DLC-1.0.16-recital/, which additionally carries 4
"Bonus voice recital" streams ported from Japanese to English
(model_tests/_merge/port_recitals.py, verified by model_tests/_merge/
verify_recitals.py). All 4 live in already-CHANGED contents (4-7), so the
CHANGED index list does not need to grow. realign_mca.py was NOT re-run on
this tree.
"""
import os
import shutil
import struct
import subprocess
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402

MU = 0x200
CHANGED = [2, 3, 4, 5, 6, 7, 8, 9, 10]
SRC_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-DLC-1.0.16-fullrate')   # input switched again (2026-09-23):
# 16 rate-reduced + 3 trimmed-only DLC voice lines restored to full quality
# (model_tests/_merge/restore_fullrate.py) on top of the glyph tree, now that
# the slot rule is known to be the .mca +0x34 offset bug, not a byte limit.
# History: -realigned (text/art+realign) -> -recital (+4 ported voice tracks) ->
# -glyph (31-glyph-gap fix) -> -fullrate (this).
ORIG_SHIPPED_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_current_extract\TGAA1-DLC-1.0.12')
JPVOICE_REF = [(os.environ['TGAA_WORK'] + '/model_tests' + r'\_current_extract\TGAA1-DLC-1.0.12-jpvoice')]
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-DLC-1.0.16-merged')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\merge_20260923'))
OLD_V, NEW_V = (3, 0, 12), (3, 1, 0)   # TMD 3.0.16 does not fit (micro max 15); carry per
# the same rule used for TGAA2 base's identical 15->16 jump (decided 2026-09-23).
# Filename and cover stamp still say 1.0.16.
COVER_REL = os.path.join('content2', 'tex', 'aoc00_magazine_BM_NOMIP_HQ.tex')

FLAVOURS = [
    dict(name='TGAA1-EN-DLC-1.0.16',
         shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-EN-DLC-v1.8a.cia')),
    dict(name='TGAA1-DLC-1.0.16',
         shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-DLC-1.0.12.cia')),
]


def build_one(flavour):
    name, shell = flavour['name'], flavour['shell']
    out = os.path.join(OUT_ROOT, '%s.cia' % name)
    work = os.path.join(WORKROOT, name, 'tree')
    verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\%s') % name
    os.makedirs(OUT_ROOT, exist_ok=True)
    if os.path.isdir(os.path.join(WORKROOT, name)):
        shutil.rmtree(os.path.join(WORKROOT, name))

    shell_c = Cia(shell)
    assert shell_c.version() == OLD_V, '%s is not the released 1.0.12: %r' % (shell, shell_c.version())
    assert shell_c.count == 16, shell_c.count
    print('== %s ==' % name)
    print('shell', os.path.basename(shell), 'version', shell_c.version(), 'contents', shell_c.count)

    os.makedirs(work, exist_ok=True)
    for i in CHANGED:
        shutil.copytree(os.path.join(SRC_ROOT, 'content%d' % i), os.path.join(work, 'content%d' % i))

    args = [sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'), shell, out, '3.1.0']
    args += ['%d=%s' % (i, os.path.join(work, 'content%d' % i)) for i in CHANGED]
    r = subprocess.run(args, capture_output=True, text=True)
    print(r.stdout[-2500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed for %s' % name)

    out_c = Cia(out)
    assert out_c.version() == NEW_V, out_c.version()
    print('built', os.path.basename(out), 'version', out_c.version(), 'contents', out_c.count)

    shell_ids = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    out_ids = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id  shell 0x%016X  built 0x%016X  match %s' % (shell_ids[0], out_ids[0], shell_ids[0] == out_ids[0]))
    print('content count  shell %d  built %d  match %s' % (shell_ids[1], out_ids[1], shell_ids[1] == out_ids[1]))
    print('content indexes match %s' % (shell_ids[2] == out_ids[2]))
    assert shell_ids == out_ids

    unchanged_ok = True
    for i in range(shell_c.count):
        if i in CHANGED:
            continue
        if shell_c.contents[i] != out_c.contents[i]:
            unchanged_ok = False
            print('  UNEXPECTED: content %d changed but was not in the replace set' % i)
    print('untouched contents (0,1,11-15) byte-identical to shell: %s' % unchanged_ok)
    assert unchanged_ok

    for i in CHANGED:
        a, b = shell_c.contents[i], out_c.contents[i]
        romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
        outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
        header_fields = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
        unexpected = [x for x in outside if not any(x[0] >= lo and x[1] <= hi for lo, hi in header_fields)]
        print('  content %-2d  size %d -> %d  header diffs outside romfs: %s  unexpected: %s'
              % (i, len(a), len(b), outside, unexpected))
        assert not unexpected, 'content %d: unexpected header bytes changed' % i

    _, extracted = RC.extract_cia(out, verify)
    all_diffs = all_missing_a = all_missing_b = 0
    for i in range(shell_c.count):
        srctree = os.path.join(SRC_ROOT, 'content%d' % i)
        outtree = os.path.join(verify, 'content%d' % i)
        diffs, missing_a, missing_b, na, nb = RC.tree_diff(srctree, outtree)
        all_diffs += len(diffs); all_missing_a += len(missing_a); all_missing_b += len(missing_b)
        if diffs or missing_a or missing_b:
            print('  content %-2d MISMATCH: %d differ, %d missing-in-built, %d extra-in-built (%d vs %d files)'
                  % (i, len(diffs), len(missing_a), len(missing_b), na, nb))
    print('romfs vs merged/realigned input, all 16 contents: %d differ, %d missing-in-built, %d extra-in-built'
          % (all_diffs, all_missing_a, all_missing_b))
    assert all_diffs == 0 and all_missing_a == 0 and all_missing_b == 0

    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h, verify


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    results = {}
    for flavour in FLAVOURS:
        out, h, verify = build_one(flavour)
        results[flavour['name']] = (out, h, verify)

    # cross-flavour: encrypted decrypts to the same romfs as the plain one
    plain_verify = results['TGAA1-EN-DLC-1.0.16'][2]
    enc_verify = results['TGAA1-DLC-1.0.16'][2]
    all_diffs = all_missing_a = all_missing_b = 0
    for i in range(16):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(plain_verify, 'content%d' % i),
                                          os.path.join(enc_verify, 'content%d' % i))
        all_diffs += len(d); all_missing_a += len(ma); all_missing_b += len(mb)
    print('plain vs encrypted flavour, romfs identical: %d differ, %d missing, %d extra (16 contents)'
          % (all_diffs, all_missing_a, all_missing_b))
    assert all_diffs == 0 and all_missing_a == 0 and all_missing_b == 0

    # cover check: content2/tex/aoc00_magazine_BM_NOMIP_HQ.tex in the built CIA == the tree's
    tree_cover = os.path.join(SRC_ROOT, 'content2', 'tex', 'aoc00_magazine_BM_NOMIP_HQ.tex')
    for name, (out, h, verify) in results.items():
        built_cover = os.path.join(verify, 'content2', 'tex', 'aoc00_magazine_BM_NOMIP_HQ.tex')
        same = open(tree_cover, 'rb').read() == open(built_cover, 'rb').read()
        print('%-22s cover matches merged tree: %s' % (name, same))
        assert same

    # stream strict check (Capcom ref = the jpvoice DLC extract), per flavour
    for name, (out, h, verify) in results.items():
        total, header_bad, prov_bad = RC.stream_strict_check(verify, ORIG_SHIPPED_ROOT, JPVOICE_REF)
        print('%-22s stream strict check: %d streams, header-bad %d, provenance-bad %d'
              % (name, total, len(header_bad), len(prov_bad)))
        for k in (header_bad + prov_bad)[:10]:
            print('   BAD', k)
        assert not header_bad and not prov_bad

    # .stqr rows: stored size must equal the actual stream length, per flavour
    sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\public_repo\tools\audio_tools'))
    import stqr as stqr_mod
    for name, (out, h, verify) in results.items():
        ok = bad = missing = 0
        for dp, _, fs in os.walk(verify):
            for f in fs:
                if not f.endswith('.stqr'):
                    continue
                p = os.path.join(dp, f)
                parts = os.path.normpath(p).split(os.sep)
                croot = os.sep.join(parts[:parts.index('sound')]) if 'sound' in parts else dp
                _, _, rows = stqr_mod.parse(open(p, 'rb').read())
                for row in rows:
                    n = row['name'].replace('/', '\\')
                    ix = n.lower().find('sound\\')
                    rel = n[ix:] if ix >= 0 else n
                    cand = os.path.join(croot, rel)
                    if not os.path.splitext(cand)[1]:
                        cand += '.mca'
                    if not os.path.exists(cand):
                        missing += 1
                    elif os.path.getsize(cand) == row['size']:
                        ok += 1
                    else:
                        bad += 1
        print('%-22s .stqr rows ok %d  bad %d  file-not-found %d' % (name, ok, bad, missing))
        assert bad == 0

    print('\nALL CHECKS PASSED')
    for name, (out, h, verify) in results.items():
        print('%s  sha256 %s  %d bytes' % (out, h, os.path.getsize(out)))


if __name__ == '__main__':
    main()
