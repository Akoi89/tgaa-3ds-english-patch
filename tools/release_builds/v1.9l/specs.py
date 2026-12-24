# -*- coding: utf-8 -*-
"""Per-id specs for build.py. Coordinates are texture px (visible window x 24..424, y 8..248)."""
TAG = dict(font='ink', mode='dark', dil=3)
SPECS = {
    200: dict(bg='E'),
    201: dict(bg='E', labels=[dict(TAG, box=(33, 20, 75, 45), thr=35, keep=[(30, 44, 80, 52)],
                                   lines=['Jurors', 'Episode 3'], xy=(35, 22), px=9, w=2, lh=1.05)]),
    202: dict(labels=[dict(TAG, box=(34, 11, 82, 22), thr=35, keep=[(62, 21, 92, 27)], col=(58, 54, 40),
                           lines=['Soseki'], xy=(40, 11), px=10, w=2)]),
    203: dict(bg='E', restore_red=[((300, 236, 340, 248), 12)], labels=[dict(TAG, box=(36, 12, 86, 27), thr=30, keep=[(58, 25, 70, 31), (70, 27, 96, 31)], col=(100, 86, 84),
                                   lines=['The Garridebs'], xy=(39, 12), px=9, w=2)]),
    204: dict(bg='E', labels=[dict(TAG, box=(34, 12, 88, 25), thr=35, keep=[(56, 25, 100, 33)],
                                   lines=['The Beates'], xy=(38, 11), px=10, w=2)]),
    205: dict(),
    206: dict(labels=[dict(TAG, box=(40, 12, 80, 22), mode='black', thr=120, satmax=45, deep=0, dil=3, keep=[(50, 22, 90, 30)], col=(22, 22, 34),
                           lines=['Stronghart'], xy=(43, 13), px=8, w=2)]),
    207: dict(),
}

BIG = dict(font='ink', mode='black', thr=205, deep=40, dil=5, col=(25, 22, 20))
SPECS.update({
    208: dict(base='orig', labels=[
        dict(box=(57, 25, 131, 44), mode='dark', thr=20, dil=5, lines=["Editor's Notes"], xy=(60, 27), px=12, font='georgiab', w=1),
        dict(box=(100, 56, 331, 200), mode='dark', thr=20, dil=5, lines=["Nineteenth-century London...", "How did you enjoy your great journey?",
             "The whole team looks forward", "to the day we meet you again", "in Ryunosuke's next adventure."],
             xy=(90, 60), px=15, font='ink', w=3, lh=1.52)]),
    209: dict(base='orig', labels=[
        dict(box=(59, 25, 128, 44), mode='dark', thr=20, dil=5, lines=["Editor's Notes"], xy=(60, 27), px=12, font='georgiab', w=1)]),
    220: dict(bg='E', labels=[dict(BIG, box=(28, 10, 100, 53), keep=[(28, 46, 51, 53), (57, 46, 82, 53)], lines=['Ryunosuke'], xy=(30, 19), px=18, w=4)]),
    227: dict(labels=[
        dict(box=(103, 86, 157, 107), mode='dark', thr=15, dil=5, lines=['Uniform', 'button'], xy=(105, 84), px=12, font='ink', w=2, S=8, track=0.5, lh=1.0, col=(78, 72, 53), gamma=0.55),
        dict(box=(106, 133, 156, 162), mode='dark', thr=15, dil=5, lines=['School', 'crest'], xy=(109, 133), px=12, font='ink', w=2, S=8, track=0.5, lh=1.0, col=(78, 72, 53), gamma=0.55)]),
    230: dict(labels=[dict(BIG, box=(44, 18, 106, 57), thr=160, keep=[(106, 38, 124, 56)], lines=['Susato'], xy=(48, 22), px=19, w=4)]),
    237: dict(labels=[dict(box=(186, 10, 300, 54), mode='red', thr=40, dil=5,
              lines=['For the front angle,', 'please turn the hair', 'silhouette this way.'], xy=(189, 10), px=12, font='ink', w=4, lh=1.18)]),
    240: dict(bg='E', labels=[dict(box=(38, 15, 92, 38), mode='dark', thr=25, dil=3, keep=[(84, 14, 120, 40)],
              lines=['Sholmes'], xy=(40, 16), px=15, font='ink', w=2),
                              dict(box=(42, 32, 54, 43), mode='lum215', dil=3, lines=[]),
                              dict(box=(66, 30, 77, 38), mode='lum215', dil=3, lines=[])]),
    250: dict(labels=[dict(box=(32, 16, 118, 32), mode='dark', thr=30, dil=3, keep=[(112, 28, 140, 42)],
              lines=['Iris Wilson'], xy=(38, 15), px=14, font='ink', w=2)]),
    253: dict(bg='E', labels=[
        dict(box=(127, 20, 186, 33), mode='red', thr=30, keep=[(127, 20, 133, 33)], lines=["Iris's magic flask"], xy=(134, 20), px=9, font='ink', w=2),
        dict(box=(139, 114, 193, 126), mode='red', thr=30, keep=[(139, 114, 145, 126)], lines=["Iris's calling card"], xy=(146, 114), px=9, font='ink', w=2),
        dict(box=(234, 8, 281, 18), mode='red', thr=30, keep=[(234, 8, 240, 18)], lines=["Iris's backpack"], xy=(241, 8), px=9, font='ink', w=2),
        dict(box=(284, 41, 331, 69), mode='dark', lines=['Mascot hangs', 'on the left'], xy=(283, 42), px=8.5, font='ink', w=2, lh=1.15)]),
    254: dict(labels=[
        dict(box=(52, 26, 104, 60), mode='red', thr=15, dil=5, lines=["Iris's lucky", 'charm', 'mascots'], xy=(55, 27), px=9.5, font='ink', w=3, S=8, track=0.25, lh=1.1, col=(172, 114, 93), gamma=0.55),
        dict(box=(317, 137, 339, 151), mode='red', thr=30, lines=['Buttons'], xy=(315, 138), px=9, font='ink', w=2)]),
    255: dict(labels=[
        dict(box=(184, 47, 224, 66), mode='lum190', dil=3, lines=['Debut'], xy=(193, 50), px=10, font='ink', w=2),
        dict(box=(264, 37, 306, 53), mode='lum200', dil=3, lines=['Outfit change'], xy=(262, 40), px=8.5, font='ink', w=2)]),
    260: dict(labels=[dict(BIG, box=(28, 9, 132, 32), lines=['Kazuma Asogi'], xy=(32, 15), px=16, w=4)]),
    270: dict(bg='E', labels=[dict(BIG, box=(36, 12, 124, 34), mode='black', thr=150, satmax=50, deep=100, keep=[(30, 34, 130, 46)],
              lines=['Prosecutor of the', 'British Empire'], xy=(44, 11), px=9.5, w=3, lh=1.0)]),
    276: dict(bg='E', labels=[
        dict(box=(249, 12, 304, 44), mode='dark', lines=['Russian?', 'England?'], xy=(250, 13), px=11, font='ink', w=1, lh=1.25),
        dict(box=(279, 65, 316, 80), mode='dark', lines=['Hood'], xy=(283, 65), px=12, font='ink', w=1),
        dict(box=(143, 57, 163, 69), mode='dark', thr=25, lines=['Purple?'], xy=(139, 58), px=8.5, font='ink', w=1),
        dict(box=(155, 71, 169, 88), mode='dark', thr=25, lines=['Flower'], xy=(150, 75), px=8.5, font='ink', w=1)]),
    283: dict(labels=[dict(box=(38, 18, 64, 29), mode='dark', thr=30, keep=[(64, 18, 84, 34)], col=(70, 52, 40),
              lines=['Korekuta'], xy=(37, 18), px=9, font='ink', w=2)]),
    284: dict(labels=[dict(box=(24, 11, 52, 23), mode='dark', thr=30, keep=[(38, 22, 70, 30)], col=(70, 50, 52),
              lines=['Nosa'], xy=(29, 11), px=10, font='ink', w=2)]),
    286: dict(labels=[dict(box=(37, 15, 64, 23), mode='dark', thr=25, keep=[(38, 23, 70, 30)], col=(110, 70, 110),
              lines=['Jezaille'], xy=(39, 13), px=9, font='ink', w=2)]),
})
for _i in (200, 218, 244, 245, 247, 251, 256, 263, 264, 265, 266, 267, 273, 275, 277, 287):
    SPECS.setdefault(_i, {})
    SPECS[_i].setdefault('bg', 'E')
SPECS[218]['alpha'] = [0.9, 0.89, 0.83]
SPECS[244]['labels'] = [
    dict(box=(130, 37, 148, 50), mode='dark', thr=30, lines=['Worn', '(off)'], xy=(130, 37), px=7.5, font='ink', w=1, lh=1.05),
    dict(box=(213, 31, 229, 44), mode='dark', thr=30, lines=['Power', 'ON!'], xy=(212, 31), px=7.5, font='ink', w=1, lh=1.05),
    dict(box=(287, 35, 328, 49), mode='dark', thr=20, dil=3, keep=[(304, 33, 313, 43)], lines=[]),
    dict(box=(287, 35, 328, 49), mode='red', thr=20, dil=3, keep=[(304, 33, 313, 43)], lines=[]),
    dict(box=(0, 0, 1, 1), noerase=True, col=(62, 56, 48), lines=['ON:'], xy=(290, 35), px=7.5, font='ink', w=1),
    dict(box=(0, 0, 1, 1), noerase=True, col=(62, 56, 48), lines=['mark'], xy=(313, 35), px=7.5, font='ink', w=1),
    dict(box=(0, 0, 1, 1), noerase=True, col=(62, 56, 48), lines=['spins'], xy=(296, 43), px=7.5, font='ink', w=1),
]
SPECS[266]['labels'] = [dict(box=(164, 176, 219, 207), mode='dark', thr=22, dil=3, lines=['Japanese', 'sword on a', 'leather belt'],
                             xy=(166, 177), px=8.5, font='ink', w=1, lh=1.15, col=(60, 58, 60))]
SPECS[274] = dict(labels=[dict(box=(214, 42, 225, 51), mode='dark', thr=25, dil=3, lines=[])])
SPECS[236] = dict(call=dict(box=[58, 205, 386, 246], px=12, lhf=1.12))
# 2026-10-09: the 2026-09-15 decision stands, brush name tags stay Japanese -> tag items removed
for _i in (201, 202, 203, 204, 206, 220, 230, 240, 250, 260, 270, 283, 284, 286):
    SPECS[_i].pop('labels', None)
