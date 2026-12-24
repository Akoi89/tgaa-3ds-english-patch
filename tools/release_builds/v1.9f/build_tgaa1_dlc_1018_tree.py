# -*- coding: utf-8 -*-
"""TGAA1 DLC 1.0.18 ROMFS TREE = shipped 1.0.17 (v1.9c, TMD 3.1.1) + the 66 Picture Book commentary
pages re-rendered with the edited t (option B, dlc_picturebook/t_fix_20260927) + the Episode 0 cover
restamped "DLC 1.0.18".

    python dlc_picturebook\\build_tgaa1_dlc_1018_tree.py

Copy of build_tgaa1_dlc_1017_tree.py, retargeted:
  - base is the SHIPPED 1.0.17 (Final\\_CURRENT\\TGAA1-EN-DLC-v1.9c.cia, TMD 3.1.1).
  - changed pages = the 66 commentary pages (t_fix_20260927/inventory.json rows made by typeset*);
    the 10 others (8 theme titles, 2 Editor's Notes) must encode byte-identical to 1.0.17.
  - extra proof: the pre-fix backup (_bak_final_pre_tfix_20260927) must encode byte-identical to
    1.0.17 for ALL 76 pages, so the only thing that moves is option B.
  - no placeholder step (1.0.17 already carries it); stamp "DLC 1.0.17" -> "DLC 1.0.18".

Checks, each against shipped files:
  0. extract the shipped v1.9c EN CIA into a reference tree and diff it against
     model_tests\\_merge\\TGAA1-DLC-1.0.17-tree (the tree 1.0.17 was packed from): 0 diff or STOP.
  1. encode all 76 pages (tex_rgba8, shipped texture as header donor; decode == PNG asserted).
  2. cover: stamped_cover('DLC 1.0.17') must reproduce the SHIPPED 1.0.17 cover byte for byte,
     then stamp STAMP.
  3. diff the finished tree against the 1.0.17 reference: exactly 66 pages + cover differ.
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
REL = os.path.join(ROOT, 'Final', '_CURRENT', 'TGAA1-EN-DLC-v1.9c.cia')
REL_SHA = '63f6a79acdacda46c83c56ef37b3edfb92fb0ec9b319c9fa897e401a2b87b53a'
MERGE = os.environ.get('MERGE_DIR', (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge'))
REF17 = os.path.join(MERGE, '_ref_TGAA1-EN-DLC-v1.9c')
TREE17 = os.path.join(MERGE, 'TGAA1-DLC-1.0.17-tree')
TREE = os.path.join(MERGE, 'TGAA1-DLC-1.0.18-tree')
WORKLOG = os.path.join(ROOT, 'Final', '_new', 'v1.9f_work')
STAMP = os.environ.get('DLC_STAMP', 'DLC 1.0.18')
COVERS = os.path.join(ROOT, 'dlc_story_audit', 'cover_build')
BAK = os.path.join(HERE, '_bak_final_pre_tfix_20260927')
INV = os.path.join(HERE, 't_fix_20260927', 'inventory.json')
CHANGED_PAGES = set(r[0] for r in json.load(open(INV)) if r[1].startswith('typeset'))
assert len(CHANGED_PAGES) == 66, len(CHANGED_PAGES)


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
            if fn in ('_source.json', '_TREE_OK'):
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


def encode_page(blob, png):
    rgb = np.asarray(Image.open(png).convert('RGB'))
    assert rgb.shape == (256, 512, 3), (png, rgb.shape)
    if blob[13] == 3:
        _, alpha = tex_rgba8.decode_rgba8(blob)
        new = tex_rgba8.encode_rgba8(blob, rgb, alpha)
        dec = tex_rgba8.decode_rgba8(new)[0]
    else:
        new = tex_rgba8.encode_rgb8(blob, rgb)
        dec = tex_rgba8.decode_rgb8(new)
        dec = dec[0] if isinstance(dec, tuple) else dec
    assert len(new) == len(blob) and new[:20] == blob[:20], png
    assert np.array_equal(np.asarray(dec)[:, :, :3], rgb), 'decode mismatch ' + png
    return new


def main():
    if os.path.exists(os.path.join(TREE, '_TREE_OK')):
        os.remove(os.path.join(TREE, '_TREE_OK'))
    os.makedirs(WORKLOG, exist_ok=True)
    print('0. reference tree + cross-check against the 1.0.17 pack input')
    assert sha(REL) == REL_SHA, 'Final/_CURRENT/TGAA1-EN-DLC-v1.9c.cia is not the shipped 63f6a79a'
    c = Cia(REL)
    assert c.version() == (3, 1, 1) and c.count == 16, (c.version(), c.count)
    extract(REL, REF17)
    ch, oa, ob = diff(REF17, TREE17)
    print('   shipped v1.9c romfs vs TGAA1-DLC-1.0.17-tree: %d changed, %d only-in-shipped, %d only-in-tree'
          % (len(ch), len(oa), len(ob)))
    if ch or oa or ob:
        print('   CHANGED:', ch[:20]); print('   ONLY IN SHIPPED:', oa[:20]); print('   ONLY IN TREE:', ob[:20])
        raise SystemExit('the shipped CIA romfs does not match the 1.0.17 tree; STOP, do not build')

    if os.path.isdir(TREE):
        shutil.rmtree(TREE)
    shutil.copytree(REF17, TREE, ignore=shutil.ignore_patterns('_source.json'))
    expected = {}

    print('1. Picture Book pages')
    where = {r['name']: r['content'] for r in csv.DictReader(open(os.path.join(HERE, 'manifest.tsv')), delimiter='\t')}
    pages = sorted(f[:-4] for f in os.listdir(os.path.join(HERE, 'final')) if f.endswith('.png'))
    assert len(pages) == 76 and CHANGED_PAGES <= set(pages)
    same, changed_pages, bak_same = 0, [], 0
    for p in pages:
        rel = '%s/tex/%s_BM_NOMIP_HQ.tex' % (where[p], p)
        dst = os.path.join(TREE, *rel.split('/'))
        blob = open(dst, 'rb').read()
        # the pre-fix page set must still be exactly what 1.0.17 carries
        if encode_page(blob, os.path.join(BAK, p + '.png')) == blob:
            bak_same += 1
        new = encode_page(blob, os.path.join(HERE, 'final', p + '.png'))
        if new == blob:
            same += 1
            if p in CHANGED_PAGES:
                raise SystemExit('commentary page %s did NOT change; option B not applied?' % p)
            continue
        if p not in CHANGED_PAGES:
            raise SystemExit('PAGE %s DIFFERS FROM SHIPPED 1.0.17 BUT IS NOT A COMMENTARY PAGE; stop.' % p)
        open(dst, 'wb').write(new)
        changed_pages.append(p)
        expected[rel] = 'Picture Book page, t glyph edit (option B)'
    print('   pre-fix backup pages encoding byte-identical to shipped 1.0.17: %d of %d' % (bak_same, len(pages)))
    assert bak_same == 76, 'the pre-fix backup no longer matches 1.0.17; stop'
    print('   %d pages encoded: %d byte-identical to shipped 1.0.17, %d changed' % (len(pages), same, len(changed_pages)))
    assert sorted(changed_pages) == sorted(CHANGED_PAGES), sorted(set(CHANGED_PAGES) ^ set(changed_pages))

    print('2. cover stamp')
    shipped_cover = open(os.path.join(REF17, 'content2', 'tex', SC.TEX % 0), 'rb').read()
    src = os.path.join(COVERS, 'simple_out_lama', 'aoc00.png')
    again, _ = stamped_cover(REF17, 'DLC 1.0.17', src)
    print('   stamp method reproduces the SHIPPED 1.0.17 cover byte for byte:', again == shipped_cover)
    assert again == shipped_cover, 'stamp method does not reproduce the shipped cover; stop'
    new_cover, rgba = stamped_cover(REF17, STAMP, src)
    cover_rel = 'content2/tex/' + SC.TEX % 0
    open(os.path.join(TREE, *cover_rel.split('/')), 'wb').write(new_cover)
    expected[cover_rel] = 'Episode 0 cover, stamp "%s"' % STAMP
    render = os.path.join(WORKLOG, 'TGAA1-DLC-1.0.18_cover_%s.png' % STAMP.replace(' ', '_'))
    Image.fromarray(rgba).save(render)
    old_rgba = SC.draw_stamp(np.asarray(Image.open(src).convert('RGBA')), 'DLC 1.0.17')
    pair = Image.new('RGBA', (rgba.shape[1] * 2 + 10, rgba.shape[0]), (30, 30, 30, 255))
    pair.paste(Image.fromarray(old_rgba), (0, 0))
    pair.paste(Image.fromarray(rgba), (rgba.shape[1] + 10, 0))
    pair.save(os.path.join(WORKLOG, 'TGAA1-DLC-1.0.18_cover_before_after.png'))
    print('   wrote', render)
    print('   wrote', os.path.join(WORKLOG, 'TGAA1-DLC-1.0.18_cover_before_after.png'))

    print('3. final diff against shipped 1.0.17')
    ch, oa, ob = diff(REF17, TREE)
    unexpected = [k for k in ch if k not in expected]
    missing = [k for k in expected if k not in ch]
    print('   %d files differ (expected %d), unexpected %d, expected-but-unchanged %d, added %d, removed %d'
          % (len(ch), len(expected), len(unexpected), len(missing), len(ob), len(oa)))
    assert not unexpected and not missing and not oa and not ob, (unexpected, missing, oa, ob)
    assert len(ch) == 67
    rows = [(k, sha(os.path.join(TREE, *k.split('/'))), expected[k]) for k in ch]
    chg = os.path.join(MERGE, 'TGAA1-DLC-1.0.18-tree_CHANGES.txt')
    with open(chg, 'w', encoding='utf-8') as f:
        f.write('TGAA1 DLC 1.0.18 tree vs shipped TGAA1-EN-DLC-v1.9c.cia (sha256 %s)\n' % sha(REL))
        f.write('Stamp: %s. Candidate build, not released.\n\n' % STAMP)
        for k, h, why in rows:
            f.write('%s  %s  %s\n' % (h, k, why))
    print('   wrote', chg)
    open(os.path.join(TREE, '_TREE_OK'), 'w').write(sha(chg))
    print('OK tree at %s' % TREE)


if __name__ == '__main__':
    main()
