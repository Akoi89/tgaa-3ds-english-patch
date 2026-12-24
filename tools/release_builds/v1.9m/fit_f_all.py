# -*- coding: utf-8 -*-
"""Fit every line of every f_ card (old text): size, anchor x/y (baseline), advance-centre. Writes work/f_fits.json
and prints the fan's pitches (baseline to baseline) by transition type."""
import json
from calib_f import load, line_box, split
from calib_f2 import best_size, AX, SS, colour
from style import text_width
from cn import *

OLD = {
    'f_credit_bgm': ['T Music', 'N Yasumasa Kitagawa'],
    'f_credit_d_ad': ['T Director', 'T Script & Planning', 'N Shu Takumi', 'T Art Direction', 'T Character Design', 'N Kazuya Nuri'],
    'f_credit_ef': ['T Effects', 'N Rika Yamada', 'N Chieko Akitsuki'],
    'f_credit_model00': ['T Character Models Lead', 'N Tomohiko Ohsumi', 'T Character Models', 'N Yasuyo Kondo', 'N Tetsuya Enomoto'],
    'f_credit_model01': ['T Character Models', 'N Tadashi Noyama', 'N Oranaka Takahiro', 'T Event Cutscenes Lead', 'N Aoi Yamamoto'],
    'f_credit_motion00': ['T Character Animations Lead', 'N Shinji Kaminaguchi', 'T Character Animations', 'N Sayuri Shintani', 'N Mizuho Kageyama'],
    'f_credit_motion01': ['T Character Animations', 'N Akiko Shibata', 'N Yoshihiro Tamura', 'N Masaya Ueda'],
    'f_credit_p': ['T Sound Manager', 'N Yoshinori Koike', 'T Assistant Producer', 'N Hirokazu Matsuura', 'T Lead Producer', 'N Shintarou Kojima'],
    'f_credit_plan': ['T Planning', 'N Yoichiro Ikeda', 'N Junshi Jodai', 'T Assistant Script Producers', 'N Kazuhiro Nakata', 'N Ryusuke Yamada'],
    'f_credit_pm_sd': ['T Planning Lead', 'T Management', 'N Shinsuke Kodama', 'T Script Producer', 'N Takashi Ito'],
    'f_credit_scroll00': ['T Settings Lead', 'N Isshin Sakurai', 'T Settings', 'N Makoto Tanaka', 'N Tomohiro Fujimoto'],
    'f_credit_scroll01': ['T Settings', 'N Tomoko Takahashi', 'N Shinya Kuwashima', 'N Miyuki Yakushiji'],
    'f_credit_soft00': ['T Programming Lead', "N Jun'ichi Shiba", 'T Programming', 'N Masahiro Kimoto', 'N Kei Hashimoto'],
    'f_credit_soft01': ['T Programming', 'N Yuuki Urabe', 'N Masayuki Tomoyoshi', 'N Yoshitaka Umebara'],
    'f_credit_sound': ['T Sound Effects Lead', 'N Yoshiki Sando', 'T Music Lead', 'N Hiromitsu Maeba'],
    'f_credit_ui': ['T Interface Lead', 'N Mikako Kobayashi', 'T Interface', 'N Uru No', 'N Marie Yamaguchi', 'N Yoichi Tagami'],
}

if __name__ == '__main__':
    res = {}
    for card, lines in OLD.items():
        a = load(card); f_t, s_t = split(a, colour)
        out = []
        for idx, kt in enumerate(lines):
            k, t = kt[0], kt[2:]
            box = line_box(card, idx)
            lo, hi = (22.5, 26.5) if k == 'N' else (13.5, 17.0)
            sc, size, x, y = best_size(f_t, t, box, lo, hi)
            if size == 0:
                print('%-18s %s %-28s NO FIT (wider than natural: fan squeezed it)' % (card, k, t))
                out.append(dict(kind=k, text=t, box=[int(v) for v in box], score=None, size=None, x=None, y=None, acx=None))
                continue
            adv = text_width(t, size, *AX)
            out.append(dict(kind=k, text=t, box=[int(v) for v in box], score=sc, size=size, x=x, y=y, acx=x + adv / 2))
            print('%-18s %s %-28s sc %.3f size %.2f base %.2f acx %.2f inkcx %.1f' % (card, k, t, sc, size, y, x + adv / 2, (box[2] + box[3]) / 2))
        res[card] = out
    json.dump(res, open(os.path.join(WORK, 'f_fits.json'), 'w'), indent=0, default=float)
    # pitches
    tr = {}
    for card, out in res.items():
        for p, q in zip(out, out[1:]):
            if p['y'] is None or q['y'] is None:
                continue
            tr.setdefault(p['kind'] + q['kind'], []).append((round(q['y'] - p['y'], 2), card))
    for k, v in sorted(tr.items()):
        print(k, sorted(v))
