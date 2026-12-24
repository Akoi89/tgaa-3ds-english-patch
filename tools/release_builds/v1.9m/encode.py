# -*- coding: utf-8 -*-
"""Encode changed cards to ETC1A4 with the shipped 20-byte header; only 4x4 blocks that differ from the shipped
decode are re-encoded (encode_rgba_search), the rest is copied byte for byte. Re-decode and compare with the RGBA.
python encode.py name1 name2 ... (names = member short names without .tex, e.g. f_credit_ef_BM_NOMIP)
Alpha is rounded to 4 bits here (the encoder would truncate)."""
import sys, json
from cn import *
from etc1_enc import encode_rgba_search

ARCS = {'f': members(CUR, 'f'), 's': members(CUR, 's')}


def run(name):
    which = name.split('_')[0]
    full, data, e = ARCS[which][name + '.tex']
    hdr, pay = data[:20], data[20:]
    old = decode(data).astype(int)
    new = np.asarray(Image.open(os.path.join(OUT, 'png', name + '.png')).convert('RGBA')).astype(int)
    q = new.copy(); q[..., 3] = np.round(q[..., 3] / 17.0).astype(int) * 17
    q[q[..., 3] == 0, :3] = 0
    diff = (q[..., 3] != old[..., 3]) | ((q[..., 3] > 0) & (np.abs(q[..., :3] - old[..., :3]).max(-1) > 0))
    newpay = encode_rgba_search(q.astype(np.uint8), pay, 256, 256, touch_mask=diff)
    blob = hdr + newpay
    assert len(blob) == len(data) == 65556
    os.makedirs(os.path.join(OUT, 'tex'), exist_ok=True)
    open(os.path.join(OUT, 'tex', name + '.tex'), 'wb').write(blob)
    dd = decode(blob).astype(int)
    vis = q[..., 3] > 0
    aerr = np.abs(dd[..., 3] - q[..., 3])
    cerr = np.abs(dd[..., :3] - q[..., :3])[vis]
    # premultiplied PSNR over the whole card (what the eye sees on a dark background)
    pm_d = dd[..., :3] * dd[..., 3:] / 255.0; pm_q = q[..., :3] * q[..., 3:] / 255.0
    mse = ((pm_d - pm_q) ** 2).mean()
    psnr = 10 * np.log10(255 ** 2 / mse) if mse > 0 else 99
    # blocks touched
    nb = sum(1 for by in range(0, 256, 4) for bx in range(0, 256, 4) if diff[by:by + 4, bx:bx + 4].any())
    # untouched pixels identical to the shipped decode?
    tb = np.zeros((256, 256), bool)
    for by in range(0, 256, 4):
        for bx in range(0, 256, 4):
            if diff[by:by + 4, bx:bx + 4].any():
                tb[by:by + 4, bx:bx + 4] = True
    untouched_same = bool((dd[~tb] == old[~tb]).all())
    # save the decode for the cmp sheets
    os.makedirs(os.path.join(WORK, 'dec'), exist_ok=True)
    Image.fromarray(dd.astype(np.uint8), 'RGBA').save(os.path.join(WORK, 'dec', name + '.png'))
    r = dict(name=name, member=full, blocks=nb, alpha_max_err=int(aerr.max()), rgb_max_err_visible=int(cerr.max()) if len(cerr) else 0,
             rgb_mean_err_visible=float(cerr.mean()) if len(cerr) else 0, psnr_premul=float(psnr), untouched_identical=untouched_same)
    print('%-34s blocks %4d alpha max %3d  rgb(visible) max %3d mean %.2f  PSNR(premul) %.1f dB  untouched identical %s' % (
        name, nb, r['alpha_max_err'], r['rgb_max_err_visible'], r['rgb_mean_err_visible'], psnr, untouched_same))
    return r


if __name__ == '__main__':
    p = os.path.join(WORK, 'encode_log.json')
    log = json.load(open(p)) if os.path.exists(p) else {}
    for n in sys.argv[1:]:
        log[n] = run(n)
        json.dump(log, open(p, 'w'), indent=1)
