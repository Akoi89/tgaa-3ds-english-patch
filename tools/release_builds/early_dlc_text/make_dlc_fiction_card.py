# -*- coding: utf-8 -*-
"""Author an English EVENT8_01_01 -- the TGAA2 DLC case 1 "this story is fiction" card.

    python make_dlc_fiction_card.py <dlc-romfs> [--apply]

The Japanese card was never translated (found in a 2026-09-03 hardware playtest: the
whole opening text showed in Japanese). No official English exists --
Chronicles ships no EVENT8_* texture at all, because the DLC mini-episodes are 3DS-only.
So this is authored, and it is the ONLY text on the card.

Layout is copied off the Japanese, not invented: five text bands at y=41/92/119/172/198,
cap height 18 px, and the block is centred on x=224 -- NOT on the image centre of 256.
Ink is the card's own warm cream (254,246,216) on pure black, both sampled from the file.
Text is drawn at 4x and box-downsampled to match the original's antialiasing.
The face is Helvetica Rounded Bold -- see FACE for why, and for what was rejected.

Format: 3DS .tex fmt 0x11 (RGB8), 512x256, 8x8 Morton tiles. `tex_rgba8.encode_rgb8`
round-trips this file byte-exactly, which is the gate for touching it.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import tex_rgba8                                              # noqa: E402

REL = 'UI/evt/EVENT8_01_01_BM_NOMIP_HQ.tex'
INK = (254, 246, 216)
CENTRE_X = 224
SS = 4                      # supersample factor
BANDS = [41, 92, 119, 172, 198]          # y of each line's cap top, from the Japanese
MAXW = 268                  # widest Japanese line (x 91..357), stay inside it

LINES = [
    "This story is a work of fiction.",
    "‘It may have happened…",
    "or it may not have…’",
    "Please simply enjoy it",
    "in that spirit.",
]

FDIRS = [os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts') + os.sep,
         os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts') + os.sep]


# Helvetica Rounded Bold. Capcom's card is a rounded gothic (丸ゴシック) -- a
# sans-serif with softened stroke ends -- and Helvetica Rounded is that same
# branch in Latin. Georgia, which this shipped with first, is a serif: right
# neither in shape nor in weight. Measured over the text block, Capcom's ink is
# 10.91% of the area; Georgia reaches 6.06%, every regular-weight sans lands
# near 6.5%, and the bold rounded face reaches 8.33% at a SMALLER fitted size
# (18pt vs 19-20), so per stroke it is the heaviest candidate tested.
#
# Read that percentage as a RANKING, never as a target: a Japanese glyph fills
# its em box and packs far more stroke into it, so no Latin face reaches 10.91%
# without looking obese. Same reason pick_size matches block WIDTH, not cap
# height.
#
# The face also has … ‘ ’ -- checked against .notdef, not assumed. Two earlier
# candidates (Harukaze, e Encan Wau) were rejected largely because they lack all
# three and would have forced "..." and a straight quote onto a card whose whole
# content is five lines.
FACE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    'dlc_story_audit', '_fontcheck', 'helvetica_rounded',
                    'HelveticaRounded-Bold.otf')


def font(name, size):
    """Resolve a face by system-font name OR by an explicit path."""
    if os.sep in name or '/' in name:
        return ImageFont.truetype(name, size)
    for d in FDIRS:
        if os.path.exists(d + name):
            return ImageFont.truetype(d + name, size)
    raise IOError(name)


def pick_size():
    """Largest FACE whose widest line still fits the Japanese block width.

    Cap height is deliberately NOT matched to the Japanese 18 px band: a Japanese glyph
    fills its em box, so a Latin cap of the same height would read far too large.
    Matching the BLOCK WIDTH is the right correspondence."""
    best = None
    for s in range(14, 40):
        f = font(FACE, s * SS)
        cap = f.getbbox('H')[3] - f.getbbox('H')[1]
        wid = max(f.getbbox(t)[2] - f.getbbox(t)[0] for t in LINES)
        if wid / SS <= MAXW:
            best = (s, f, cap / SS, wid / SS)
    return best


def main():
    root = sys.argv[1]
    apply = '--apply' in sys.argv
    path = os.path.join(root, REL)
    donor = open(path, 'rb').read()

    size, f, cap, wid = pick_size()
    print('%s %dpt  cap=%.1fpx (JP 18)  widest=%.1fpx (JP<=%d)'
          % (os.path.basename(FACE), size, cap, wid, MAXW))

    big = Image.new('RGB', (512 * SS, 256 * SS), (0, 0, 0))
    d = ImageDraw.Draw(big)
    for text, ytop in zip(LINES, BANDS):
        bb = f.getbbox(text)
        x = CENTRE_X * SS - (bb[2] + bb[0]) // 2
        d.text((x, ytop * SS - bb[1]), text, font=f, fill=INK)
    img = big.resize((512, 256), Image.BOX)

    rgb = np.asarray(img).copy()
    out = tex_rgba8.encode_rgb8(donor, rgb)
    assert len(out) == len(donor), (len(out), len(donor))
    assert tex_rgba8.decode_rgb8(out).tobytes() == rgb.tobytes(), 're-decode mismatch'

    prev = os.environ.get('CARD_PREVIEW')
    if prev:
        img.save(prev)
        print('preview ->', prev)
    if apply:
        # NEVER write the backup inside the tree -- build.py packs the whole tree
        # into the romfs, and a stray .jpbak ships as a real 393 KB DLC file.
        bak = os.path.join(os.path.dirname(root.rstrip('/\\')), '_orig_backup_20260903')
        os.makedirs(bak, exist_ok=True)
        # Write the backup ONCE. `donor` is whatever is in the tree right now, so
        # on any re-run it is our own English card -- overwriting would destroy
        # Capcom's Japanese original and leave no way back.
        jp = os.path.join(bak, os.path.basename(REL) + '.jpbak')
        if not os.path.exists(jp):
            open(jp, 'wb').write(donor)
        else:
            print('backup already exists, kept:', jp)
        open(path, 'wb').write(out)
        print('WRITTEN %s  (original kept in %s)' % (REL, bak))
    else:
        print('dry run -- pass --apply to write')


if __name__ == '__main__':
    main()
