# -*- coding: utf-8 -*-
"""TGAA1 DLC 1.0.17 ROMFS TREE = released 1.0.16 (v1.9b, TMD 3.1.0) + 51 new
Picture Book pages + the Episode 0 cover restamped "DLC 1.0.17".

    python dlc_picturebook\\build_tgaa1_dlc_1017_tree.py

LOCAL TEST BUILD ONLY. Copy of build_tgaa1_dlc_1016_tree.py, retargeted:
  - base is the RELEASED 1.0.16 (TGAA1-EN-DLC-v1.9.cia), not 1.0.12; there is no
    "held gallery text" step this time, 1.0.16 already shipped that.
  - the changed-page set is the 51 pages in
    dlc_picturebook\\review\\bigger_20260924\\CHANGED_PAGES.txt (not the old 10),
    read from disk rather than hardcoded, since that file is the sign-off record.
  - the stamp goes from "DLC 1.0.16" to "DLC 1.0.17" (env DLC_STAMP overrides).

Every step is checked against shipped files instead of trusted:
  0. extract the RELEASED Final\\_CURRENT\\TGAA1-EN-DLC-v1.9.cia into a reference
     tree and diff it against model_tests\\_merge\\TGAA1-DLC-1.0.16-fullrate
     (the tree the 1.0.16 merge step packed from). They must be byte-identical,
     0 changed/added/removed -- if not, STOP, do not build.
  1. EVERY page in final\\ (76) is encoded (tex_rgba8, shipped texture as header
     donor). The 25 pages NOT in CHANGED_PAGES.txt must come out BYTE-IDENTICAL
     to released 1.0.16, proving final\\ minus the approved pages still matches
     the release. Exactly the 51 listed pages may differ.
  2. cover stamp: first prove stamped_cover('DLC 1.0.16') reproduces the SHIPPED
     1.0.16 cover byte for byte, then stamp STAMP (default 'DLC 1.0.17').
  3. diff the finished tree against the 1.0.16 reference: only the expected
     files (51 pages + cover) may differ.
"""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'testimony_pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'dlc_ai_voice'))
sys.path.insert(0, os.path.join(ROOT, 'jpvoice'))
sys.path.insert(0, HERE)
from cia import Cia                                  # noqa: E402
from inventory import romfs_of_ncch                  # noqa: E402
import tex_rgba8                                     # noqa: E402
import stamp_dlc_covers as SC                        # noqa: E402

T3 = os.path.join(ROOT, '3dstool', '3dstool.exe')
REL = os.path.join(ROOT, 'Final', '_CURRENT', 'TGAA1-EN-DLC-v1.9.cia')
MERGE = os.environ.get('MERGE_DIR', (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge'))
REF16 = os.path.join(MERGE, '_ref_TGAA1-EN-DLC-v1.9')
FULLRATE = os.path.join(MERGE, 'TGAA1-DLC-1.0.16-fullrate')
TREE = os.path.join(MERGE, 'TGAA1-DLC-1.0.17-tree')
STAMP = os.environ.get('DLC_STAMP', 'DLC 1.0.17')
COVERS = os.path.join(ROOT, 'dlc_story_audit', 'cover_build')
CHANGED_LIST = os.path.join(HERE, 'review', 'bigger_20260924', 'CHANGED_PAGES.txt')
CHANGED_PAGES = set(l.strip() for l in open(CHANGED_LIST, encoding='utf-8') if l.strip())


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def extract(cia_path, dest):
    if os.path.isdir(dest) and os.path.exists(os.path.join(dest, '_source.json')):
        src = json.load(open(os.path.join(dest, '_source.json')))
        if src.get('sha256') == sha(cia_path):
            print('  %s already extracted from the same CIA' % os.path.basename(dest))
            return
        shutil.rmtree(dest)
    os.makedirs(dest, exist_ok=True)
    c = Cia(cia_path)
    for i, blob in enumerate(c.contents):
        raw = romfs_of_ncch(blob)
        if raw is None:
            continue
        td = tempfile.mkdtemp(prefix='rf_')
        img = os.path.join(td, 'r.romfs')
        open(img, 'wb').write(raw)
        r = subprocess.run([T3, '-xtf', 'romfs', img, '--romfs-dir', os.path.join(dest, 'content%d' % i)],
                           capture_output=True, text=True)
        shutil.rmtree(td, ignore_errors=True)
        if r.returncode:
            raise SystemExit('3dstool failed on content %d: %s' % (i, r.stderr))
    json.dump({'cia': cia_path, 'sha256': sha(cia_path), 'version': c.version()},
              open(os.path.join(dest, '_source.json'), 'w'), indent=1)
    print('  extracted %s: %d contents, TMD %d.%d.%d' % (os.path.basename(cia_path), c.count, *c.version()))


def files(tree):
    out = {}
    for dp, _, fs in os.walk(tree):
        for fn in fs:
            if fn == '_source.json':
                continue
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, tree).replace(os.sep, '/')] = p
    return out


def diff(a, b):
    fa, fb = files(a), files(b)
    only_a = sorted(set(fa) - set(fb))
    only_b = sorted(set(fb) - set(fa))
    changed = sorted(k for k in set(fa) & set(fb) if open(fa[k], 'rb').read() != open(fb[k], 'rb').read())
    return changed, only_a, only_b


def stamped_cover(ref, version, src):
    donor = open(os.path.join(ref, 'content2', 'tex', SC.TEX % 0), 'rb').read()
    rgba = np.asarray(Image.open(src).convert('RGBA'))
    rgba = SC.draw_stamp(rgba, version)
    return SC.encode_rgba8(donor, rgba[:, :, :3], rgba[:, :, 3]), rgba


def main():
    if os.path.exists(os.path.join(TREE, '_TREE_OK')):
        os.remove(os.path.join(TREE, '_TREE_OK'))
    print('0. reference tree + cross-check against the fullrate merge input')
    extract(REL, REF16)
    ch, oa, ob = diff(REF16, FULLRATE)
    print('   released v1.9 romfs vs TGAA1-DLC-1.0.16-fullrate: %d changed, %d only-in-released, '
          '%d only-in-fullrate' % (len(ch), len(oa), len(ob)))
    if ch or oa or ob:
        print('   CHANGED:', ch[:20])
        print('   ONLY IN RELEASED:', oa[:20])
        print('   ONLY IN FULLRATE:', ob[:20])
        raise SystemExit('the released CIA romfs does not match the fullrate tree; STOP, do not build')

    if os.path.isdir(TREE):
        shutil.rmtree(TREE)
    shutil.copytree(REF16, TREE, ignore=shutil.ignore_patterns('_source.json'))
    expected = {}

    print('1. Picture Book pages')
    where = {r['name']: r['content'] for r in csv.DictReader(open(os.path.join(HERE, 'manifest.tsv')), delimiter='\t')}
    pages = sorted(f[:-4] for f in os.listdir(os.path.join(HERE, 'final')) if f.endswith('.png'))
    same, changed_pages = 0, []
    for p in pages:
        rel = '%s/tex/%s_BM_NOMIP_HQ.tex' % (where[p], p)
        dst = os.path.join(TREE, *rel.split('/'))
        blob = open(dst, 'rb').read()
        rgb = np.asarray(Image.open(os.path.join(HERE, 'final', p + '.png')).convert('RGB'))
        assert rgb.shape == (256, 512, 3), (p, rgb.shape)
        if blob[13] == 3:
            _, alpha = tex_rgba8.decode_rgba8(blob)
            new = tex_rgba8.encode_rgba8(blob, rgb, alpha)
            dec = tex_rgba8.decode_rgba8(new)[0]
        else:
            new = tex_rgba8.encode_rgb8(blob, rgb)
            dec = tex_rgba8.decode_rgb8(new)
            dec = dec[0] if isinstance(dec, tuple) else dec
        assert len(new) == len(blob) and new[:20] == blob[:20], p
        assert np.array_equal(np.asarray(dec)[:, :, :3], rgb), 'decode mismatch ' + p
        if new == blob:
            same += 1
            continue
        if p not in CHANGED_PAGES:
            raise SystemExit('PAGE %s DIFFERS FROM SHIPPED 1.0.16 BUT IS NOT ONE OF THE 51 IN '
                              'CHANGED_PAGES.txt. final\\ has drifted since 1.0.16; stop and find out why.' % p)
        open(dst, 'wb').write(new)
        changed_pages.append(p)
        expected[rel] = 'Picture Book page, larger type'
    print('   %d pages encoded: %d byte-identical to shipped 1.0.16, %d changed'
          % (len(pages), same, len(changed_pages)))
    assert sorted(changed_pages) == sorted(CHANGED_PAGES), sorted(set(CHANGED_PAGES) ^ set(changed_pages))

    print('2. cover stamp')
    shipped_cover = open(os.path.join(REF16, 'content2', 'tex', SC.TEX % 0), 'rb').read()
    src = os.path.join(COVERS, 'simple_out_lama', 'aoc00.png')
    again, _ = stamped_cover(REF16, 'DLC 1.0.16', src)
    print('   stamp method reproduces the SHIPPED 1.0.16 cover byte for byte:', again == shipped_cover)
    assert again == shipped_cover, 'stamp method does not reproduce the shipped cover; stop'
    new_cover, rgba = stamped_cover(REF16, STAMP, src)
    cover_rel = 'content2/tex/' + SC.TEX % 0
    open(os.path.join(TREE, *cover_rel.split('/')), 'wb').write(new_cover)
    expected[cover_rel] = 'Episode 0 cover, stamp "%s"' % STAMP
    render = os.path.join(MERGE, 'TGAA1-DLC-1.0.17_cover_%s.png' % STAMP.replace(' ', '_'))
    Image.fromarray(rgba).save(render)
    old_rgba = SC.draw_stamp(np.asarray(Image.open(src).convert('RGBA')), 'DLC 1.0.16')
    pair = Image.new('RGBA', (rgba.shape[1] * 2 + 10, rgba.shape[0]), (30, 30, 30, 255))
    pair.paste(Image.fromarray(old_rgba), (0, 0))
    pair.paste(Image.fromarray(rgba), (rgba.shape[1] + 10, 0))
    pair.save(os.path.join(MERGE, 'TGAA1-DLC-1.0.17_cover_before_after.png'))
    print('   wrote', render)
    print('   wrote', os.path.join(MERGE, 'TGAA1-DLC-1.0.17_cover_before_after.png'))

    # 2026-09-24 (v1.9c): issues 9-13 gallery placeholders in English, kept as
    # placeholders (translate_placeholders.py; 278 strings, width-checked).
    print('2c. issues 9-13 placeholder text')
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'dlc_story_audit', 'translate_placeholders.py'),
                        TREE, '--apply'], capture_output=True, text=True)
    print('   ' + r.stdout.strip().replace('\n', '\n   '))
    assert r.returncode == 0 and 'total translated 278' in r.stdout and 'over the shipped width: 0' in r.stdout \
        and 'untranslated Japanese left: 0' in r.stdout, r.stderr[-800:]
    for i, c in zip(range(9, 14), range(11, 16)):
        expected['content%d/msg/aoc%02d_jpn.gmd' % (c, i)] = 'issue %d gallery placeholders in English' % i

    print('3. final diff against released 1.0.16')
    ch, oa, ob = diff(REF16, TREE)
    unexpected = [k for k in ch if k not in expected]
    missing = [k for k in expected if k not in ch]
    print('   %d files differ (expected %d), unexpected %d, expected-but-unchanged %d, added %d, removed %d'
          % (len(ch), len(expected), len(unexpected), len(missing), len(ob), len(oa)))
    assert not unexpected and not missing and not oa and not ob, (unexpected, missing, oa, ob)
    rows = [(k, sha(os.path.join(TREE, *k.split('/'))), expected[k]) for k in ch]
    with open(os.path.join(MERGE, 'TGAA1-DLC-1.0.17-tree_CHANGES.txt'), 'w', encoding='utf-8') as f:
        f.write('TGAA1 DLC 1.0.17 tree vs released TGAA1-EN-DLC-v1.9.cia (sha256 %s)\n' % sha(REL))
        f.write('Stamp: %s. LOCAL TEST BUILD, not for release.\n\n' % STAMP)
        for k, h, why in rows:
            f.write('%s  %s  %s\n' % (h, k, why))
    print('   wrote TGAA1-DLC-1.0.17-tree_CHANGES.txt')
    # completion marker: build_tgaa1_dlc_1017.py refuses to pack without it (2026-09-24: a failed tree
    # run left a half-written tree and the packer happily built CIAs from it)
    open(os.path.join(TREE, '_TREE_OK'), 'w').write(sha(os.path.join(MERGE, 'TGAA1-DLC-1.0.17-tree_CHANGES.txt')))
    print('OK tree at %s' % TREE)


if __name__ == '__main__':
    main()
