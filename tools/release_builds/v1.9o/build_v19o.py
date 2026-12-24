# -*- coding: utf-8 -*-
"""v1.9o = shipped v1.9n update CIAs + the English eManual as content index 1 (issue #4).

  TGAA1-base-3.4.0.cia  = shipped TGAA1-base-3.3.15.cia (467364687dd9...) with the .code stamp b'ENG 3.3.15' -> b'ENG 3.4.0'
                          (same field, hashes repaired as in build_t1upd.py), TMD (3,3,15) -> (3,4,0), manual added.
  TGAA2-base-1.0.30.cia = shipped TGAA2-base-1.0.29.cia (bb961d4f8d5f...) with the title atlas restamped 'ENG 1.0.30'
                          (same path as build_t2.py), TMD (3,1,13) -> (3,1,14), manual added.
  The manual CFAs are <TGAA_WORK>\\emanual\\build\\manual_t1.cfa / manual_t2.cfa (emtool pack of work\\real\\a_t1 / a_t2).
add_content(..., ticket_access=True) (cia.py; hardware untested).

    python -X utf8 -B build_v19o.py 1|2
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
NEW = os.path.join(R, 'Final', '_new', 'v1.9o')
SCR = (os.environ['TGAA_WORK'] + r'\v19o')
MAN = (os.environ['TGAA_WORK'] + r'\emanual\build\manual_t%s.cfa') % G
os.makedirs(NEW, exist_ok=True)
os.makedirs(SCR, exist_ok=True)

if G == '1':
    SHELL = os.path.join(CUR, 'TGAA1-base-3.3.15.cia')
    SHELL_SHA = '467364687dd9a34ac7abeacafa93555674734f9ae32a07a38f8af3b33c304e29'
    OUT = os.path.join(NEW, 'TGAA1-base-3.4.0.cia')
    OLD_V, NEW_V = (3, 3, 15), (3, 4, 0)
    CODE_OFF = 0xD6B88
    FIELD_OLD = b'ENG 3.3.15\x00\x00\x01\x00\x00\x01'
    FIELD_NEW = b'ENG 3.4.0\x00\x00\x00\x01\x00\x00\x01'
    assert len(FIELD_OLD) == len(FIELD_NEW) == 16
else:
    SHELL = os.path.join(CUR, 'TGAA2-base-1.0.29.cia')
    SHELL_SHA = 'bb961d4f8d5f3f2d5cb43c8bb715b4c7894f761caaa3d336025d4816338751e9'
    OUT = os.path.join(NEW, 'TGAA2-base-1.0.30.cia')
    OLD_V, NEW_V = (3, 1, 13), (3, 1, 14)
    TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'


def stamp_ncch(ncch):
    d = bytearray(ncch)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytes(d[start:start + size])
        assert code.count(b'ENG 3.') == 1 and code.find(b'ENG 3.3.15\x00') == CODE_OFF, 'stamp not where it was'
        assert code[CODE_OFF:CODE_OFF + 16] == FIELD_OLD, code[CODE_OFF:CODE_OFF + 16]
        code = code[:CODE_OFF] + FIELD_NEW + code[CODE_OFF + 16:]
        assert code[CODE_OFF:CODE_OFF + 16] == FIELD_NEW and len(code) == size
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(code).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def main():
    assert RC.sha256_file(SHELL) == SHELL_SHA, 'shell is not the shipped v1.9n update'
    print('shell sha256 OK', SHELL_SHA)
    manual = open(MAN, 'rb').read()
    assert manual[0x100:0x104] == b'NCCH' and len(manual) % 64 == 0, 'manual is not a CFA / not 64-aligned'
    print('manual', MAN, len(manual), 'bytes sha256', hashlib.sha256(manual).hexdigest())
    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, shell_c.version()
    n0 = shell_c.count
    assert n0 == 1, n0

    if G == '1':
        stamped0 = stamp_ncch(shell_c.contents[0])
        diff = RC.diff_ranges(shell_c.contents[0], stamped0)
        print('stamp step: content0 byte ranges changed:', [(hex(a), hex(b)) for a, b in diff])
        c = Cia(SHELL)
        c.add_content(manual, ticket_access=True)
        c.write(OUT, replace={0: stamped0}, version=NEW_V)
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
        again, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.29')
        assert again == shipped_title, 'stamp_tex(shipped 1.0.29 atlas, "ENG 1.0.29") is not the shipped atlas'
        print('restamp proof: stamp_tex(SHIPPED atlas, "ENG 1.0.29") == shipped atlas, %d bytes, 0 differ' % len(shipped_title))
        new_title, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.30')
        assert new_title != shipped_title and len(new_title) == len(shipped_title)
        open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)
        r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                            SHELL, STEP, '3.1.14', '0=%s' % WORK], capture_output=True, text=True)
        print(r.stdout[-800:], r.stderr[-800:])
        if r.returncode:
            raise SystemExit('build.py failed')
        step_c = Cia(STEP)
        assert step_c.version() == NEW_V, step_c.version()
        expect0 = step_c.contents[0]
        step_c.add_content(manual, ticket_access=True)
        step_c.write(OUT, version=NEW_V)

    out_c = Cia(OUT)                                  # re-parse verifies every content hash
    assert out_c.version() == NEW_V, out_c.version()
    assert out_c.count == 2 and out_c.indices == [0, 1] and out_c.cids == [0, 1], (out_c.count, out_c.indices, out_c.cids)
    assert out_c.contents[1] == manual, 'content 1 is not the manual'
    assert out_c.contents[0] == expect0, 'content 0 differs from the intended one'
    ids_s, ids_o = RC.title_id(shell_c), RC.title_id(out_c)
    assert ids_s == ids_o, (hex(ids_s), hex(ids_o))
    a, b = shell_c.contents[0], out_c.contents[0]
    diff0 = RC.diff_ranges(a, b)
    print('content 0 vs shipped shell: %d changed ranges %s' % (len(diff0), [(hex(x), hex(y)) for x, y in diff0][:12]))
    print('title id', hex(ids_o), 'version', out_c.version(), 'contents', out_c.count, 'content1 bytes', len(out_c.contents[1]))
    print('OK', OUT, os.path.getsize(OUT), 'bytes sha256', RC.sha256_file(OUT))


if __name__ == '__main__':
    main()
