# -*- coding: utf-8 -*-
"""TGAA1-base-3.3.13 (v1.9l: txtcut pages, movie subtitles, pictures, demo3 gui + stamp) =
shipped v1.9k TGAA1-base-3.3.12.cia (sha256 3c73f5dd...) with the files in fix_t1upd/content0 (gmds, arcs, textures, demo3 gui)
REPLACED in place (no new or removed files) + the .code stamp
b'ENG 3.3.12\\x00' -> b'ENG 3.3.13\\x00' (same 11 bytes in the 12-byte literal field at .code 0xD6B88; v1.9h
BUILD_LOG "room checked"), ExeFS .code hash and NCCH ExeFS superblock hash repaired (stamp_ncch).
TMD (3, 3, 12) -> (3, 3, 13). Copied from v1.9h_work/build_t1upd.py; only the constants changed.

    python -B build_t1upd.py
"""
import hashlib, os, shutil, struct, subprocess, sys

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
from patch_code_string import exefs_files, MU         # noqa: E402
import rebuild_common as RC                            # noqa: E402

W = os.path.join(R, 'Final', '_new', 'v1.9l_work')
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA1-base-3.3.12.cia')
EXPECT_SHELL_SHA = '3c73f5dda94f90e98eb39a7b2815a7c79920597c7f354af8ba03ae42a948c8e2'
FIX_DIR = os.path.join(W, 'fix_t1upd', 'content0')
WORKROOT = os.path.join(W, 'build_t1upd')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
STAMPED = os.path.join(WORKROOT, 'shell-stamped.cia')
OUT = os.path.join(R, 'Final', '_new', 'v1.9l', 'TGAA1-base-3.3.13.cia')
VERIFY = os.path.join(WORKROOT, 'verify')
STAMP_OLD, STAMP_NEW = b'ENG 3.3.12\x00', b'ENG 3.3.13\x00'
assert len(STAMP_OLD) == len(STAMP_NEW) == 11
CODE_OFF = 0xD6B88
OLD_V, NEW_V = (3, 3, 12), (3, 3, 13)


def stamp_ncch(ncch):
    d = bytearray(ncch)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytes(d[start:start + size])
        assert code.count(b'ENG 3.3.') == 1 and code.find(STAMP_OLD) == CODE_OFF, 'stamp not where it was'
        # the 12-byte field: 'ENG 3.3.12' + 2 NULs, then the literal word 0x01000001 read by ldr at 0x1D6B30
        assert code[CODE_OFF:CODE_OFF + 16] == b'ENG 3.3.12\x00\x00\x01\x00\x00\x01', code[CODE_OFF:CODE_OFF + 16]
        code = code[:CODE_OFF] + STAMP_NEW + code[CODE_OFF + len(STAMP_OLD):]
        assert code[CODE_OFF:CODE_OFF + 16] == b'ENG 3.3.13\x00\x00\x01\x00\x00\x01', code[CODE_OFF:CODE_OFF + 16]
        assert len(code) == size
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(code).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    assert RC.sha256_file(SHELL) == EXPECT_SHELL_SHA, 'shell is not shipped v1.9k 3.3.12'
    print('shell sha256 OK', EXPECT_SHELL_SHA)
    repl = sorted(os.path.relpath(os.path.join(dp, f), FIX_DIR).replace(os.sep, '/')
                  for dp, _, fs in os.walk(FIX_DIR) for f in fs)
    print('replacement files (%d): %s' % (len(repl), repl))

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, shell_c.version()
    stamped0 = stamp_ncch(shell_c.contents[0])
    shell_c.write(STAMPED, replace={0: stamped0}, version=NEW_V)
    stamped_c = Cia(STAMPED)
    diff = RC.diff_ranges(shell_c.contents[0], stamped_c.contents[0])
    print('stamp step: content0 byte ranges changed: %s' % [(hex(a), hex(b)) for a, b in diff])
    exo, files = exefs_files(bytearray(stamped_c.contents[0]))
    idx, cs, cl = [(i, st, sz) for i, n, st, sz in files if n == b'.code'][0]
    s = CODE_OFF
    allowed = [(cs + s, cs + s + len(STAMP_OLD)), (0x1C0, 0x1E0),
               (exo + 0x200 - (idx + 1) * 0x20, exo + 0x200 - idx * 0x20)]
    bad = [r for r in diff if not any(r[0] >= lo and r[1] <= hi for lo, hi in allowed)]
    assert not bad, bad
    code_diff = [r for r in diff if cs <= r[0] < cs + cl]
    print('  .code bytes changed: %d (%s) = .code offsets %s' % (
        sum(b - a for a, b in code_diff), code_diff, [(hex(a - cs), hex(b - cs)) for a, b in code_diff]))

    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)
    # round 2: the shipped romfs carries a 2-byte '/.done' ("ok", an old extraction marker); strip it
    done = os.path.join(WORK, '.done')
    assert os.path.isfile(done), 'shipped tree has no /.done (expected one)'
    os.remove(done)
    assert not os.path.exists(done)
    print('round 2: removed /.done from the WORK tree')
    for n in repl:
        t = os.path.join(WORK, n.replace('/', os.sep))
        assert os.path.isfile(t), 'would be a NEW file: %s' % n
        shutil.copyfile(os.path.join(FIX_DIR, n.replace('/', os.sep)), t)
    print('replaced %d files, all pre-existing' % len(repl))

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        STAMPED, OUT, '3.3.13', '0=%s' % WORK], capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed')

    out_c = Cia(OUT)
    assert out_c.version() == NEW_V, out_c.version()
    a, b = stamped_c.contents[0], out_c.contents[0]
    romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
    outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
    hf = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    bad2 = [r for r in outside if not any(r[0] >= lo and r[1] <= hi for lo, hi in hf)]
    print('romfs splice: outside-romfs ranges %s, unexpected %s' % (outside, bad2))
    assert not bad2
    assert shell_c.contents[0][0x200:0x600] == out_c.contents[0][0x200:0x600], 'exheader changed'
    print('exheader identical shell->built: True')
    ids_s = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    ids_o = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id / count / indexes match:', ids_s == ids_o, hex(ids_o[0]))
    assert ids_s == ids_o

    RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    d1, ma, mb, na, nb = RC.tree_diff(WORK, tree0)
    print('built romfs vs WORK: %d vs %d files, %d differ, %d extra, %d missing' % (na, nb, len(d1), len(ma), len(mb)))
    assert not d1 and not ma and not mb
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    print('built romfs vs shipped 3.3.12: %d differ (expect %d), %d extra, %d missing %s (expect [\'.done\'])'
          % (len(d2), len(repl), len(ma2), len(mb2), mb2))
    assert sorted(d2) == repl and not ma2 and mb2 == ['.done']
    assert '.done' not in RC.tree_files(tree0) and not os.path.exists(os.path.join(tree0, '.done'))
    print('round 2: /.done absent from the built romfs: True')
    print('OK', OUT, 'version', out_c.version(), 'sha256', RC.sha256_file(OUT), os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
