# -*- coding: utf-8 -*-
"""TGAA1-base-3.3.6 (Dance of Deduction note-card font fix, v1.9d, 2026-09-25) =
shipped v1.9c TGAA1-base-3.3.5.cia (sha256 3b97089aa0085ae5f7bb304b0819814b
3474553e76f3589fc2275179efb8f1c9) with ONE romfs file swapped:

  content0/archive/UI_cmn_jpn.arc, replaced by the chosen option C
  arc (model_tests/_dancefont/out/TGAA1/C_fit_engine/UI_cmn_jpn.arc, sha256
  fcad26c8cab9e1d21db175917001da86fa7c1a9e01c9ec3049f851d92498c36c). Only the
  5 font_tag members (Dance of Deduction note-card font) differ from the
  shipped arc; every other member is byte-identical (checked below).

Plus the version stamp: .code carries the literal b'ENG 3.3.5\\0' at a fixed
slot; replaced in place with b'ENG 3.3.6\\0' (same length), repairing the
ExeFS per-file hash and the NCCH ExeFS superblock hash the same way
build_tgaa1_335_fontD.py's stamp_ncch() did.

Unlike the fontD builders this one starts from a FRESH extraction of the
shipped v1.9c CIA (not a robocopied _merge tree): the shipped CIA is
extracted straight into model_tests/_rebuild/TGAA1-base-3.3.6-dance/fresh/,
copied once into the work tree, and only the one arc is swapped there.

TMD version: (3, 3, 4) -> (3, 3, 5) -> (3, 3, 6) has tracked the displayed
number 1:1 for every TGAA1 build since 3.2.4 (see build_tgaa1_325..335); the
TMD micro field is 4 bits (max 15) and 6 is well inside range, so (3, 3, 6)
is used here, matching the same convention.

LOCAL TEST BUILD, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa1_336_dance.py
"""
import hashlib
import os
import shutil
import struct
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
from patch_code_string import exefs_files, MU         # noqa: E402
import rebuild_common as RC                            # noqa: E402
from dgs2tool.arc import parse_arc                      # noqa: E402

SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA1-base-3.3.5.cia')
EXPECT_SHELL_SHA = '3b97089aa0085ae5f7bb304b0819814b3474553e76f3589fc2275179efb8f1c9'
DANCE_ARC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_dancefont\out\TGAA1\C_fit_engine\UI_cmn_jpn.arc')
EXPECT_ARC_SHA = 'fcad26c8cab9e1d21db175917001da86fa7c1a9e01c9ec3049f851d92498c36c'
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-base-3.3.6-dance')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
STAMPED = os.path.join(WORKROOT, 'shell-stamped.cia')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9d'))
OUT = os.path.join(OUT_ROOT, 'TGAA1-base-3.3.6.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.6-dance')
STAMP_OLD, STAMP_NEW = b'ENG 3.3.5', b'ENG 3.3.6'
OLD_V, NEW_V = (3, 3, 5), (3, 3, 6)
ARC_REL = 'archive/UI_cmn_jpn.arc'
EXPECT_DIFF = [ARC_REL]   # only romfs file that changes; .code is exefs, checked separately
FONT_TAG_MEMBERS = sorted([
    'UI/0_system/00_font/together/font_tag_topic01_jpn.gfd',
    'UI/0_system/00_font/together/font_tag_topic01_jpn_00_AM_NOMIP.tex',
    'UI/0_system/00_font/together/font_tag_conc01_jpn.gfd',
    'UI/0_system/00_font/together/font_tag_conc01_jpn_00_AM_NOMIP.tex',
    'UI/0_system/00_font/together/font_tag_conc01_jpn_01_AM_NOMIP.tex',
])


def stamp_ncch(ncch):
    d = bytearray(ncch)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytearray(d[start:start + size])
        assert bytes(code).count(STAMP_OLD) == 1, 'stamp %r not found exactly once' % STAMP_OLD
        code = bytearray(bytes(code).replace(STAMP_OLD, STAMP_NEW))
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(bytes(code)).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def check_stamp_only(a_bytes, b_bytes):
    diff = RC.diff_ranges(a_bytes, b_bytes)
    exo, files = exefs_files(bytearray(b_bytes))
    code_start = [st for i, n, st, sz in files if n == b'.code'][0]
    code_len = [sz for i, n, st, sz in files if n == b'.code'][0]
    ca = a_bytes[code_start:code_start + code_len]
    s = ca.find(STAMP_OLD)
    want_code = (code_start + s, code_start + s + len(STAMP_OLD))
    allowed = [want_code, (0x1C0, 0x1E0)]
    idx = [i for i, n, st, sz in files if n == b'.code'][0]
    slot = (exo + 0x200 - (idx + 1) * 0x20, exo + 0x200 - idx * 0x20)
    allowed.append(slot)
    unexpected = [r for r in diff if not any(r[0] >= lo and r[1] <= hi for lo, hi in allowed)]
    return diff, unexpected, want_code


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(OUT_ROOT, exist_ok=True)

    got_shell_sha = RC.sha256_file(SHELL)
    assert got_shell_sha == EXPECT_SHELL_SHA, 'shipped v1.9c TGAA1 shell does not match the expected sha256: %s' % got_shell_sha
    got_arc_sha = RC.sha256_file(DANCE_ARC)
    assert got_arc_sha == EXPECT_ARC_SHA, 'approved dance-font arc does not match the expected sha256: %s' % got_arc_sha
    print('shell sha256 OK, dance arc sha256 OK')

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the shipped v1.9c (3.3.5): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    stamped_content0 = stamp_ncch(shell_c.contents[0])
    shell_c.write(STAMPED, replace={0: stamped_content0}, version=NEW_V)
    stamped_c = Cia(STAMPED)
    diff, unexpected, want_code = check_stamp_only(shell_c.contents[0], stamped_c.contents[0])
    assert not unexpected, 'stamp step touched unexpected bytes: %r' % unexpected
    print('stamp step: %d byte range(s) changed in content0 (%s), all inside the stamp + its hash slots'
          % (len(diff), diff))

    # FRESH extraction of the shipped v1.9c CIA -- not an old _merge tree.
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    print('fresh extraction of shipped v1.9c CIA:', fresh0)

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)

    # swap in the approved arc, and prove only the 5 font_tag members changed
    old_arc = parse_arc(open(os.path.join(WORK, ARC_REL), 'rb').read())
    new_arc = parse_arc(open(DANCE_ARC, 'rb').read())
    om = {e.name: e.data for e in old_arc['entries']}
    nm = {e.name: e.data for e in new_arc['entries']}
    assert set(om) == set(nm), 'arc member set changed: %s' % (set(om) ^ set(nm))
    arc_diff = sorted(n for n in om if om[n] != nm[n])
    print('archive/UI_cmn_jpn.arc members that differ from v1.9c: %d (expect exactly %s)' % (len(arc_diff), FONT_TAG_MEMBERS))
    assert arc_diff == FONT_TAG_MEMBERS, 'unexpected arc member set changed: %s' % arc_diff
    shutil.copyfile(DANCE_ARC, os.path.join(WORK, ARC_REL))

    import subprocess
    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        STAMPED, OUT, '3.3.6', '0=%s' % WORK], capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed')

    out_c = Cia(OUT)
    assert out_c.version() == NEW_V, out_c.version()
    print('built', os.path.basename(OUT), 'version', out_c.version(), 'contents', out_c.count)

    a, b = stamped_c.contents[0], out_c.contents[0]
    romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
    outside_romfs = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
    header_fields = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    unexpected2 = [r for r in outside_romfs if not any(r[0] >= lo and r[1] <= hi for lo, hi in header_fields)]
    print('romfs splice: content size %d -> %d bytes, romfs offset 0x%X' % (len(a), len(b), romfs_off))
    print('  byte ranges outside the romfs: %s' % outside_romfs)
    for lo, hi in outside_romfs:
        print('    0x%X..0x%X  old=%s  new=%s' % (lo, hi, a[lo:hi].hex(), b[lo:hi].hex()))
    print('  unexpected outside-romfs ranges: %s' % unexpected2)
    assert not unexpected2, 'unexpected header bytes changed by the splice'

    # exheader must be byte-identical between shell and built CIA
    exh_shell = shell_c.contents[0][0x200:0x600]
    exh_out = out_c.contents[0][0x200:0x600]
    print('exheader identical shell->built:', exh_shell == exh_out)
    assert exh_shell == exh_out, 'exheader changed'

    shell_ids = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    out_ids = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id  shell 0x%016X  built 0x%016X  match %s' % (shell_ids[0], out_ids[0], shell_ids[0] == out_ids[0]))
    print('content count  shell %d  built %d  match %s' % (shell_ids[1], out_ids[1], shell_ids[1] == out_ids[1]))
    print('content indexes  shell %s  built %s  match %s' % (shell_ids[2], out_ids[2], shell_ids[2] == out_ids[2]))
    assert shell_ids == out_ids

    # romfs vs the WORK input tree, file for file
    _, extracted = RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    diffs, missing_a, missing_b, na, nb = RC.tree_diff(WORK, tree0)
    print('romfs vs WORK input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the SHIPPED v1.9c CIA (sha256 3b97089a...): only the one arc may differ
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    print('vs shipped v1.9c (3b97089a): %d files differ (expect exactly %s), %d extra (expect 0), '
          '%d missing (expect 0)' % (len(d2), EXPECT_DIFF, len(ma2), len(mb2)))
    print('  differing files: %s' % sorted(d2))
    assert sorted(d2) == EXPECT_DIFF, 'unexpected romfs differences vs the shipped v1.9c CIA'
    assert not ma2, 'extra-in-built files found: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # the built arc itself must equal the approved arc exactly
    built_arc_sha = RC.sha256_file(os.path.join(tree0, ARC_REL))
    print('built arc sha256:', built_arc_sha, 'match approved:', built_arc_sha == EXPECT_ARC_SHA)
    assert built_arc_sha == EXPECT_ARC_SHA

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   version %d.%d.%d, title screen will read %s' % (NEW_V + (STAMP_NEW.decode(),)))
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
