# -*- coding: utf-8 -*-
"""python finish.py id[,id...] [--src out]   (input: out/<id>_new_rgb.png (RGB) or out/<id>_new_rgba.png)
-> PB/<id>_new.png (RGBA, 512x256), PB/<id>_new.tex (shipped header, tex_rgba8 encoder), PB/<id>_cmp.png
(JP | shipped | new, visible window, 2x nearest, mid-grey, labelled), PB/<id>_cmp_bw.png for alpha
textures; second-decoder check (image_audit dec.py) -> work/out/<id>_check.json"""
import hashlib, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
W = os.path.dirname(os.path.abspath(__file__))
PB = os.path.dirname(W)
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_audit_20261009'))
import tex_rgba8   # noqa: E402
import dec         # noqa: E402
IDMAP = json.load(open(os.path.join(W, 'idmap.json')))
SH = (os.environ['TGAA_ROOT'] + r'\_gaps\issue1_20261007\_trees\T1dlc')
VIS = (24, 8, 424, 248)
COVER_VIS = (24, 14, 424, 230)


def sheet(ims, labels, box, bg=(128, 128, 128), s=2):
    cw, ch = (box[2] - box[0]) * s, (box[3] - box[1]) * s
    out = Image.new('RGB', (len(ims) * (cw + 8) - 8, ch + 18), bg)
    d = ImageDraw.Draw(out)
    for k, (im, lab) in enumerate(zip(ims, labels)):
        b = Image.new('RGBA', im.size, bg + (255,)); b.alpha_composite(im.convert('RGBA'))
        out.paste(b.convert('RGB').crop(box).resize((cw, ch), Image.NEAREST), (k * (cw + 8), 18))
        d.text((k * (cw + 8) + 4, 3), lab, fill=(255, 255, 0) if bg != (255, 255, 255) else (0, 0, 160))
    return out


def finish(i):
    info = IDMAP[str(i)]
    mem = info['member']
    blob = open(os.path.join(SH, *mem.split('/')), 'rb').read()
    jp = Image.open(os.path.join(W, 'jp', '%d.png' % i)).convert('RGBA')
    shp = Image.open(os.path.join(W, 'sh', '%d.png' % i)).convert('RGBA')
    pa = os.path.join(W, 'out', '%d_new_rgba.png' % i)
    if os.path.exists(pa):
        new = np.asarray(Image.open(pa).convert('RGBA')).copy()
    else:
        rgb = np.asarray(Image.open(os.path.join(W, 'out', '%d_new_rgb.png' % i)).convert('RGB'))
        alpha = np.asarray(jp)[:, :, 3]        # keep the original's alpha
        new = np.dstack([rgb, alpha])
    assert new.shape == (256, 512, 4)
    if blob[13] == 3:
        enc = tex_rgba8.encode_rgba8(blob, new[:, :, :3], new[:, :, 3])
    else:
        assert (new[:, :, 3] == 255).all()
        enc = tex_rgba8.encode_rgb8(blob, new[:, :, :3])
    assert len(enc) == len(blob) and enc[:20] == blob[:20]
    d2, note = dec.decode(enc)
    err = int(np.abs(d2.astype(int) - new.astype(int)).max())
    newim = Image.fromarray(new)
    newim.save(os.path.join(PB, '%d_new.png' % i))
    open(os.path.join(PB, '%d_new.tex' % i), 'wb').write(enc)
    box = COVER_VIS if 'magazine' in info['page'] else VIS
    sheet([jp, shp, newim], ['%d JP' % i, '%d shipped' % i, '%d new' % i], box).save(os.path.join(PB, '%d_cmp.png' % i))
    has_alpha = int(new[:, :, 3].min()) < 255 or int(np.asarray(jp)[:, :, 3].min()) < 255
    if has_alpha:
        a = sheet([jp, shp, newim], ['%d JP on black' % i, 'shipped', 'new'], box, (0, 0, 0))
        b = sheet([jp, shp, newim], ['%d JP on white' % i, 'shipped', 'new'], box, (255, 255, 255))
        c = Image.new('RGB', (a.width, a.height * 2 + 6), (128, 128, 128)); c.paste(a, (0, 0)); c.paste(b, (0, a.height + 6))
        c.save(os.path.join(PB, '%d_cmp_bw.png' % i))
    chk = dict(id=i, member=mem, sha256=hashlib.sha256(enc).hexdigest(), decoder2=note, max_err=err,
               psnr='inf' if err == 0 else 'n/a', bytes_same_as_shipped=enc == blob, alpha_sheet=has_alpha)
    json.dump(chk, open(os.path.join(W, 'out', '%d_check.json' % i), 'w'), indent=1)
    print(i, info['page'], 'sha', chk['sha256'][:12], 'dec2 max err', err, 'same as shipped' if enc == blob else 'changed', flush=True)


if __name__ == '__main__':
    for i in sys.argv[1].split(','):
        finish(int(i))
