# -*- coding: utf-8 -*-
"""Clean (unstamped) plate for picture #219, the TGAA1 DLC Episode 0 cover, so build_t1dlc.py can stamp "DLC 1.0.22"
the way every release has (stamp_dlc_covers.draw_stamp draws ON TOP; the staged 219 already carries "DLC 1.0.21",
so it cannot be restamped directly).

Recipe = the PB share's own (PB/work/covers_run.py variant B, PB/STATE.md checkpoint 3): covers_pb.build(0) run from
the read-only dlc_story_audit/cover_build folder with COVER_ERASE=lama, COVER_FONT=PB/work/fonts/Candarab_lnum.ttf,
COVER_OUTLINE=2, COVER_SHADOW=220, COVER_GLOW=40. Nothing is written outside v1.9l_work.

Proof: encode_rgba8(shipped cover header, draw_stamp(plate, "DLC 1.0.21")) must equal the staged PB/219_new.tex byte
for byte (sha from PB/FIXES.tsv). Writes cover219_plate.png only if the proof holds.
    python -B make_cover219_plate.py
"""
import csv, hashlib, os, sys
import numpy as np
from PIL import Image
R = os.environ['TGAA_ROOT']
PB = os.path.join(R, '_gaps', 'image_fix_20261009', 'PB')
CB = os.path.join(R, 'dlc_story_audit', 'cover_build')
W = os.path.join(R, 'Final', '_new', 'v1.9l_work')
os.environ.update(COVER_ERASE='lama', COVER_FONT=os.path.join(PB, 'work', 'fonts', 'Candarab_lnum.ttf'),
                  COVER_OUTLINE='2', COVER_SHADOW='220', COVER_GLOW='40')
sys.path.insert(0, os.path.join(CB, 'lib'))
sys.path.insert(0, os.path.join(R, 'dlc_picturebook'))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, os.path.join(PB, 'src'))
sys.dont_write_bytecode = True
os.chdir(CB)
import covers_pb as C          # noqa: E402
import stamp_dlc_covers as SC  # noqa: E402

row = [r for r in csv.DictReader(open(os.path.join(PB, 'FIXES.tsv'), encoding='utf-8'), delimiter='\t') if r['id'] == '219'][0]
staged = open(os.path.join(PB, '219_new.tex'), 'rb').read()
assert hashlib.sha256(staged).hexdigest() == row['sha256'].strip(), 'staged 219 != FIXES.tsv'
donor = open(os.path.join(W, 'fresh_t1dlc', 'content2', 'tex', SC.TEX % 0), 'rb').read()
plate = np.asarray(C.build(0).convert('RGBA'))
st = SC.draw_stamp(plate, 'DLC 1.0.21')
enc = SC.encode_rgba8(donor, st[:, :, :3], st[:, :, 3])
ok = enc == staged
print('plate %s; draw_stamp(plate, "DLC 1.0.21") encoded == staged PB/219_new.tex (sha %s): %s'
      % (plate.shape, row['sha256'][:16], ok))
if not ok:
    a = np.frombuffer(enc, np.uint8); b = np.frombuffer(staged, np.uint8)
    print('  differing bytes: %d of %d' % (int((a != b).sum()) if len(a) == len(b) else -1, len(b)))
    raise SystemExit('PROOF FAILED: plate not written')
Image.fromarray(plate).save(os.path.join(W, 'cover219_plate.png'))
print('wrote cover219_plate.png, sha256 %s' % hashlib.sha256(open(os.path.join(W, 'cover219_plate.png'), 'rb').read()).hexdigest())
