# -*- coding: utf-8 -*-
"""TGAA1-base-3.3.7 (speech-bubble line-wrap fix, v1.9e, 2026-09-26) =
shipped v1.9d TGAA1-base-3.3.6.cia (sha256 1cd3328d6e0c0e17ce85b4e223aa7da
76ab74585d1c2cccaf561314185d1e63c) with 28 romfs script files REPLACED
in place (no new files, no removed files):

  romfs script/_output/*.gmd, 28 of them, listed in GMD_FILES below, each
  taken from model_tests/_bubble/out/TGAA1/script/_output/. These are the
  finished, emulator-checked re-wraps so no bubble line runs past the
  bottom-screen bubble. sha256 of every input file is asserted below and
  printed in full in the build log.

Plus the version stamp: .code carries the literal b'ENG 3.3.6\\0' at a fixed
slot; replaced in place with b'ENG 3.3.7\\0' (same length), repairing the
ExeFS per-file hash and the NCCH ExeFS superblock hash the same way
build_tgaa1_336_dance.py's stamp_ncch() did.

Starts from a FRESH extraction of the shipped v1.9d CIA (not a robocopied
tree): extracted straight into
model_tests/_rebuild/TGAA1-base-3.3.7-bubble/fresh/, copied once into the
work tree, and only the 28 gmds + the stamp are changed there. Every target
path is asserted to already exist in that fresh v1.9d tree before being
overwritten (replacement only).

TMD version: (3, 3, 6) -> (3, 3, 7), continuing the 1:1 mapping to the
displayed number used by every TGAA1 build since 3.2.4.

LOCAL TEST BUILD, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa1_337_bubble.py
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

SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA1-base-3.3.6.cia')
EXPECT_SHELL_SHA = '1cd3328d6e0c0e17ce85b4e223aa7da76ab74585d1c2cccaf561314185d1e63c'
SRC_DIR = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_bubble\out\TGAA1\script\_output')
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-base-3.3.7-bubble')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
STAMPED = os.path.join(WORKROOT, 'shell-stamped.cia')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9e'))
OUT = os.path.join(OUT_ROOT, 'TGAA1-base-3.3.7.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.7-bubble')
STAMP_OLD, STAMP_NEW = b'ENG 3.3.6', b'ENG 3.3.7'
OLD_V, NEW_V = (3, 3, 6), (3, 3, 7)

GMD_FILES = sorted([
    '_macro00_jpn.gmd', '_macro02_jpn.gmd', '_macro03_jpn.gmd', '_macro04_jpn.gmd',
    '_sce00_c005_0001_jpn.gmd', '_sce00_c014_0011_jpn.gmd', '_sce00_evidence_jpn.gmd',
    '_sce01_c002_0007_jpn.gmd', '_sce01_c002_0008_jpn.gmd', '_sce01_c004_0008_jpn.gmd',
    '_sce01_c004_0009_jpn.gmd', '_sce01_c005_0004_jpn.gmd', '_sce01_c005_0005_jpn.gmd',
    '_sce01_c005_0007_jpn.gmd', '_sce01_c005_0009_jpn.gmd', '_sce01_evidence_jpn.gmd',
    '_sce02_c107_0001_jpn.gmd', '_sce02_c107_0005_jpn.gmd', '_sce02_evidence_jpn.gmd',
    '_sce03_c004_0006_jpn.gmd', '_sce03_c004_0007_jpn.gmd', '_sce03_c104_0003_jpn.gmd',
    '_sce03_evidence_jpn.gmd', '_sce04_c002_0013_jpn.gmd', '_sce04_c002_0014_jpn.gmd',
    '_sce04_c202_0003_jpn.gmd', '_sce04_c305_0001_jpn.gmd', '_sce04_evidence_jpn.gmd',
])
assert len(GMD_FILES) == 28
GMD_REL = ['script/_output/%s' % n for n in GMD_FILES]
EXPECT_DIFF = sorted(GMD_REL)   # only these romfs files change; .code is exefs, checked separately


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
    assert got_shell_sha == EXPECT_SHELL_SHA, 'shipped v1.9d TGAA1 shell does not match the expected sha256: %s' % got_shell_sha
    print('shell sha256 OK')

    print('input gmd sha256:')
    input_sha = {}
    for n in GMD_FILES:
        p = os.path.join(SRC_DIR, n)
        h = RC.sha256_file(p)
        input_sha[n] = h
        print('  %-32s %s  %d bytes' % (n, h, os.path.getsize(p)))

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the shipped v1.9d (3.3.6): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    stamped_content0 = stamp_ncch(shell_c.contents[0])
    shell_c.write(STAMPED, replace={0: stamped_content0}, version=NEW_V)
    stamped_c = Cia(STAMPED)
    diff, unexpected, want_code = check_stamp_only(shell_c.contents[0], stamped_c.contents[0])
    assert not unexpected, 'stamp step touched unexpected bytes: %r' % unexpected
    print('stamp step: %d byte range(s) changed in content0 (%s), all inside the stamp + its hash slots'
          % (len(diff), diff))

    # FRESH extraction of the shipped v1.9d CIA -- not an old _merge tree.
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    print('fresh extraction of shipped v1.9d CIA:', fresh0)

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)

    # replace only the 28 named script gmds; every target path must already exist.
    for n in GMD_FILES:
        target = os.path.join(WORK, 'script', '_output', n)
        assert os.path.isfile(target), 'target path missing in v1.9d romfs (would be a NEW file): %s' % target
        shutil.copyfile(os.path.join(SRC_DIR, n), target)
    print('replaced %d gmd files under script/_output/ (all target paths pre-existed)' % len(GMD_FILES))

    import subprocess
    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        STAMPED, OUT, '3.3.7', '0=%s' % WORK], capture_output=True, text=True)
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

    # vs the SHIPPED v1.9d CIA: only the 28 gmds may differ, nothing new, nothing missing.
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    print('vs shipped v1.9d (1cd3328d): %d files differ (expect exactly %d), %d extra (expect 0), '
          '%d missing (expect 0)' % (len(d2), len(EXPECT_DIFF), len(ma2), len(mb2)))
    print('  differing files: %s' % sorted(d2))
    assert sorted(d2) == EXPECT_DIFF, 'unexpected romfs differences vs the shipped v1.9d CIA'
    assert not ma2, 'extra-in-built files found: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # each built gmd must equal its input file exactly
    for n in GMD_FILES:
        built_sha = RC.sha256_file(os.path.join(tree0, 'script', '_output', n))
        assert built_sha == input_sha[n], 'built gmd %s does not match input (%s != %s)' % (n, built_sha, input_sha[n])
    print('all %d built gmds match their input files byte for byte' % len(GMD_FILES))

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   version %d.%d.%d, title screen will read %s' % (NEW_V + (STAMP_NEW.decode(),)))
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
