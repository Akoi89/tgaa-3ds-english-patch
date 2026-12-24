import os
import numpy as np
from PIL import Image
D = (os.environ['TGAA_WORK'] + r'\pics\redraw\gemini_fit\medical')
O = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical')
g = np.array(Image.open(os.path.join(D, 'g256.png')).convert('RGB')).astype(np.float64)
j = np.array(Image.open((os.environ['TGAA_WORK'] + r'\pics\tex\item0_03_10_1_jp.png')).convert('RGB')).astype(np.float64)[0:358, 256:512]
# two anchors per channel: empty paper patch and outer frame line; ONE gain/offset per channel
def anchors(im):
    paper = im[190:250, 40:200].reshape(-1, 3).mean(0)
    frame = im[100:300, 14:18].reshape(-1, 3).mean(0)
    return paper, frame
pg, fg = anchors(g); pj, fj = anchors(j)
gain = (pj - fj) / (pg - fg)
off = pj - gain * pg
print('paper gem', pg.round(1), 'jp', pj.round(1), 'frame gem', fg.round(1), 'jp', fj.round(1))
print('gain', gain.round(3), 'offset', off.round(1))
g2 = np.clip(g * gain + off, 0, 255)
print('after: paper', anchors(g2)[0].round(1), 'frame', anchors(g2)[1].round(1))
Image.fromarray(np.round(g2).astype(np.uint8)).save(os.path.join(D, 'g256_toned.png'))
medA = np.array(Image.open(os.path.join(O, 'medA_1_512.png')).convert('RGB'))
G2 = medA.copy()
G2[0:358, 256:512] = np.round(g2).astype(np.uint8)
Image.fromarray(G2).save(os.path.join(D, 'G2_1_512.png'))
jp = np.array(Image.open((os.environ['TGAA_WORK'] + r'\pics\tex\item0_03_10_1_jp.png')).convert('RGB'))
print('rows 358-511 right half equal JP:', bool((G2[358:, 256:] == jp[358:, 256:]).all()), ' left half equals medA:', bool((G2[:, :256] == medA[:, :256]).all()))
