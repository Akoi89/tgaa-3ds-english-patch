# -*- coding: utf-8 -*-
"""TGAA1 DLC 1.0.16 ROMFS TREE = released 1.0.12 + held 1.0.15 gallery text + 10 Picture Book pages.

    python dlc_picturebook\\build_tgaa1_dlc_1016_tree.py
STOPS AT THE TREE. No CIA, no realign_mca.py, no install. The merge step runs realign last and
packages both flavours.

Every step is checked against the shipped files instead of trusted:
  1. extract the RELEASED Final\\_CURRENT\\TGAA1-DLC-1.0.12.cia and the held 1.0.15 into reference
     trees (3dstool decrypts the CFA contents);
  2. 1.0.15 vs 1.0.12 must differ in EXACTLY the 9 msg/aoc*.gmd files its README names; copy them;
  3. EVERY page in final\\ is encoded (tex_rgba8, shipped texture as header donor). Pages other than
     the 10 expanded ones must come out BYTE-IDENTICAL to 1.0.12, which proves final\\ minus this
     change is still what shipped. Only the 10 may differ;
  4. cover stamp: first prove stamped_cover('DLC 1.0.12') reproduces the SHIPPED 1.0.12 cover byte
     for byte, then stamp STAMP (default 'DLC 1.0.16', env DLC_STAMP overrides);
  5. diff the finished tree against the 1.0.12 reference: only the expected files may differ.
"""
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
REL = os.path.join(ROOT, 'Final', '_CURRENT', 'TGAA1-DLC-1.0.12.cia')
HELD = os.path.join(ROOT, 'Final', '_staged', 'TGAA1-DLC-1.0.15-gallery', 'TGAA1-DLC-1.0.15.cia')
MERGE = os.environ.get('MERGE_DIR', (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge'))
REF12 = os.path.join(MERGE, '_ref_TGAA1-DLC-1.0.12')
REF15 = os.path.join(MERGE, '_ref_TGAA1-DLC-1.0.15')
TREE = os.path.join(MERGE, 'TGAA1-DLC-1.0.16-tree')
STAMP = os.environ.get('DLC_STAMP', 'DLC 1.0.16')
COVERS = os.path.join(ROOT, 'dlc_story_audit', 'cover_build')
EXPANDED = {'aoc01_design_03', 'aoc01_design_05', 'aoc02_design_00', 'aoc02_design_05', 'aoc03_design_00',
            'aoc04_design_00', 'aoc04_design_01', 'aoc04_design_07', 'aoc05_design_00', 'aoc06_design_01'}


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
    print('1. reference trees')
    extract(REL, REF12)
    extract(HELD, REF15)

    print('2. held 1.0.15 gallery text')
    ch, oa, ob = diff(REF12, REF15)
    print('   1.0.15 vs 1.0.12: %d changed, %d only-in-1.0.12, %d only-in-1.0.15' % (len(ch), len(oa), len(ob)))
    assert not oa and not ob, (oa[:5], ob[:5])
    assert len(ch) == 9 and all('/msg/aoc' in k and k.endswith('.gmd') for k in ch), ch
    if os.path.isdir(TREE):
        shutil.rmtree(TREE)
    shutil.copytree(REF12, TREE, ignore=shutil.ignore_patterns('_source.json'))
    for k in ch:
        shutil.copyfile(os.path.join(REF15, *k.split('/')), os.path.join(TREE, *k.split('/')))
    expected = {k: 'gallery text (held 1.0.15)' for k in ch}

    print('3. Picture Book pages')
    import csv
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
        if p not in EXPANDED:
            raise SystemExit('PAGE %s DIFFERS FROM SHIPPED 1.0.12 BUT IS NOT ONE OF THE 10. final\\ has '
                             'drifted since 1.0.12; stop and find out why.' % p)
        open(dst, 'wb').write(new)
        changed_pages.append(p)
        expected[rel] = 'Picture Book page, larger type'
    print('   %d pages encoded: %d byte-identical to shipped 1.0.12, %d changed' % (len(pages), same, len(changed_pages)))
    assert sorted(changed_pages) == sorted(EXPANDED), sorted(set(EXPANDED) ^ set(changed_pages))

    print('4. cover stamp')
    shipped_cover = open(os.path.join(REF12, 'content2', 'tex', SC.TEX % 0), 'rb').read()
    src = os.path.join(COVERS, 'simple_out_lama', 'aoc00.png')
    again, _ = stamped_cover(REF12, 'DLC 1.0.12', src)
    print('   stamp method reproduces the SHIPPED 1.0.12 cover byte for byte:', again == shipped_cover)
    assert again == shipped_cover, 'stamp method does not reproduce the shipped cover; stop'
    new_cover, rgba = stamped_cover(REF12, STAMP, src)
    cover_rel = 'content2/tex/' + SC.TEX % 0
    open(os.path.join(TREE, *cover_rel.split('/')), 'wb').write(new_cover)
    expected[cover_rel] = 'Episode 0 cover, stamp "%s"' % STAMP
    render = os.path.join(MERGE, 'TGAA1-DLC-1.0.16_cover_%s.png' % STAMP.replace(' ', '_'))
    Image.fromarray(rgba).save(render)
    old_rgba = SC.draw_stamp(np.asarray(Image.open(src).convert('RGBA')), 'DLC 1.0.12')
    pair = Image.new('RGBA', (rgba.shape[1] * 2 + 10, rgba.shape[0]), (30, 30, 30, 255))
    pair.paste(Image.fromarray(old_rgba), (0, 0))
    pair.paste(Image.fromarray(rgba), (rgba.shape[1] + 10, 0))
    pair.save(os.path.join(MERGE, 'TGAA1-DLC-1.0.16_cover_before_after.png'))

    print('5. final diff against released 1.0.12')
    ch, oa, ob = diff(REF12, TREE)
    unexpected = [k for k in ch if k not in expected]
    missing = [k for k in expected if k not in ch]
    print('   %d files differ (expected %d), unexpected %d, expected-but-unchanged %d, added %d, removed %d'
          % (len(ch), len(expected), len(unexpected), len(missing), len(ob), len(oa)))
    assert not unexpected and not missing and not oa and not ob, (unexpected, missing, oa, ob)
    rows = [(k, sha(os.path.join(TREE, *k.split('/'))), expected[k]) for k in ch]
    with open(os.path.join(MERGE, 'TGAA1-DLC-1.0.16-tree_CHANGES.txt'), 'w', encoding='utf-8') as f:
        f.write('TGAA1 DLC 1.0.16 tree vs released TGAA1-DLC-1.0.12.cia (sha256 %s)\n' % sha(REL))
        f.write('Stamp: %s. NOT realigned (realign_mca.py runs last, in the merge step).\n\n' % STAMP)
        for k, h, why in rows:
            f.write('%s  %s  %s\n' % (h, k, why))
    print('   wrote TGAA1-DLC-1.0.16-tree_CHANGES.txt')
    print('OK tree at %s' % TREE)


if __name__ == '__main__':
    main()
