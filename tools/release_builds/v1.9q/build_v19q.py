# -*- coding: utf-8 -*-
"""v1.9q = shipped v1.9p update CIAs + the retaken eManual (Track B, issue #4) as content index 1.

  TGAA1-base-3.4.2.cia  = shipped TGAA1-base-3.4.1.cia (ec0f4de5...) with the .code stamp b'ENG 3.4.1' -> b'ENG 3.4.2'
                          (same 16-byte field, hashes repaired as in build_v19o.py), TMD (3,4,1) -> (3,4,2), content 1 replaced.
  TGAA2-base-1.0.32.cia = shipped TGAA2-base-1.0.31.cia (c16064f5...) with the title atlas restamped 'ENG 1.0.32'
                          (stamp_title_versions.stamp_tex, build.py), TMD (3,1,15) -> (3,2,0), content 1 replaced.
  The manual CFAs are <TGAA_WORK>\\emanual\\trackb\\packjob\\manual_t1.cfa / manual_t2.cfa.

    python -X utf8 -B build_v19q.py 1|2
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

G = sys.argv[1]
CUR = os.path.join(R, 'Final', '_CURRENT')
NEW = os.path.join(R, 'Final', '_new', 'v1.9q')
SCR = (os.environ['TGAA_WORK'] + r'\v19q')
MAN = (os.environ['TGAA_WORK'] + r'\emanual\trackb\packjob\manual_t%s.cfa') % G
os.makedirs(NEW, exist_ok=True)
os.makedirs(SCR, exist_ok=True)

if G == '1':
    SHELL = os.path.join(CUR, 'TGAA1-base-3.4.1.cia')
    SHELL_SHA = 'ec0f4de5a0d881aecc64cd948a56b3e5ba4c69e2a9939a1e75a0781cf9ebfa95'
    OUT = os.path.join(NEW, 'TGAA1-base-3.4.2.cia')
    OLD_V, NEW_V = (3, 4, 1), (3, 4, 2)
    CODE_OFF = 0xD6B88
    OLD_STAMP, NEW_STAMP = b'ENG 3.4.1\x00', b'ENG 3.4.2\x00'
else:
    SHELL = os.path.join(CUR, 'TGAA2-base-1.0.31.cia')
    SHELL_SHA = 'c16064f5ba2b7f07c385ee909027fe489acd52422609d6d9bae652af57ae6701'
    OUT = os.path.join(NEW, 'TGAA2-base-1.0.32.cia')
    OLD_V, NEW_V = (3, 1, 15), (3, 2, 0)
    TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'


def stamp_ncch(ncch):
    d = bytearray(ncch)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytes(d[start:start + size])
        assert code.count(b'ENG 3.') == 1 and code[CODE_OFF:CODE_OFF + len(OLD_STAMP)] == OLD_STAMP, 'stamp not where it was'
        code = code[:CODE_OFF] + NEW_STAMP + code[CODE_OFF + len(NEW_STAMP):]
        assert code[CODE_OFF:CODE_OFF + len(NEW_STAMP)] == NEW_STAMP and len(code) == size
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(code).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def main():
    assert RC.sha256_file(SHELL) == SHELL_SHA, 'shell is not the shipped v1.9p update'
    print('shell sha256 OK', SHELL_SHA)
    manual = open(MAN, 'rb').read()
    assert manual[0x100:0x104] == b'NCCH' and len(manual) % 64 == 0, 'manual is not a CFA / not 64-aligned'
    print('manual', MAN, len(manual), 'bytes sha256', hashlib.sha256(manual).hexdigest())
    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, shell_c.version()
    assert shell_c.count == 2 and shell_c.indices == [0, 1], (shell_c.count, shell_c.indices)

    if G == '1':
        stamped0 = stamp_ncch(shell_c.contents[0])
        diff = RC.diff_ranges(shell_c.contents[0], stamped0)
        print('stamp step: content0 byte ranges changed:', [(hex(a), hex(b)) for a, b in diff])
        shell_c.write(OUT, replace={0: stamped0, 1: manual}, version=NEW_V)
        expect0 = stamped0
    else:
        WORKROOT = os.path.join(SCR, 'build_t2')
        FRESH = os.path.join(WORKROOT, 'fresh')
        WORK = os.path.join(WORKROOT, 'tree')
        STEP = os.path.join(WORKROOT, 'step.cia')
        os.makedirs(WORKROOT, exist_ok=True)
        RC.extract_cia(SHELL, FRESH)
        fresh0 = os.path.join(FRESH, 'content0')
        if os.path.isdir(WORK):
            shutil.rmtree(WORK)
        shutil.copytree(fresh0, WORK)
        import stamp_title_versions as stv
        shipped_title = open(os.path.join(fresh0, TITLE_REL), 'rb').read()
        again, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.31')
        assert again == shipped_title, 'stamp_tex(shipped 1.0.31 atlas, "ENG 1.0.31") is not the shipped atlas'
        print('restamp proof: stamp_tex(SHIPPED atlas, "ENG 1.0.31") == shipped atlas, %d bytes, 0 differ' % len(shipped_title))
        new_title, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.32')
        assert new_title != shipped_title and len(new_title) == len(shipped_title)
        open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)
        r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                            SHELL, STEP, '3.2.0', '0=%s' % WORK], capture_output=True, text=True)
        print(r.stdout[-800:], r.stderr[-800:])
        if r.returncode:
            raise SystemExit('build.py failed')
        step_c = Cia(STEP)
        assert step_c.version() == NEW_V, step_c.version()
        assert step_c.count == 2 and step_c.contents[1] == shell_c.contents[1], 'build.py changed content 1'
        expect0 = step_c.contents[0]
        step_c.write(OUT, replace={1: manual}, version=NEW_V)
        shutil.rmtree(WORKROOT)

    out_c = Cia(OUT)                                  # re-parse verifies every content hash
    assert out_c.version() == NEW_V, out_c.version()
    assert out_c.count == 2 and out_c.indices == [0, 1] and out_c.cids == shell_c.cids, (out_c.count, out_c.indices, out_c.cids)
    assert out_c.contents[1] == manual, 'content 1 is not the manual'
    assert out_c.contents[0] == expect0, 'content 0 differs from the intended one'
    ids_s, ids_o = RC.title_id(shell_c), RC.title_id(out_c)
    assert ids_s == ids_o, (hex(ids_s), hex(ids_o))
    # ticket: same bitmap and version follows the TMD
    a, b = shell_c.contents[0], out_c.contents[0]
    diff0 = RC.diff_ranges(a, b)
    print('content 0 vs shipped shell: %d changed ranges %s' % (len(diff0), [(hex(x), hex(y)) for x, y in diff0][:12]))
    print('ticket bitmap byte', hex(out_c.raw[out_c.tik + 0x2D0]), 'was', hex(shell_c.raw[shell_c.tik + 0x2D0]))
    print('title id', hex(ids_o), 'version', out_c.version(), 'contents', out_c.count, 'content1 bytes', len(out_c.contents[1]))
    print('OK', OUT, os.path.getsize(OUT), 'bytes sha256', RC.sha256_file(OUT))


if __name__ == '__main__':
    main()
