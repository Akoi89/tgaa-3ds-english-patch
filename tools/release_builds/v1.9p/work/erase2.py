import os
import sys
sys.path.insert(0, os.environ['TGAA_WORK'] + '/_shared')
import numpy as np, cv2
from PIL import Image
import lama_gpu
W=(os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work')
jp=np.array(Image.open((os.environ['TGAA_WORK'] + r'\pics\tex\item0_03_10_1_jp.png')).convert('RGB'))
L=jp.astype(np.float32).mean(2)
paper=cv2.medianBlur(L.astype(np.uint8),31).astype(np.float32)
d=paper-L
H,Wd=L.shape
def box_mask(box,thr,grow,mode='d'):
    x0,y0,x1,y1=box
    sub=np.zeros((H,Wd),np.uint8)
    sub[y0:y1,x0:x1]=((d if mode=='d' else None)[y0:y1,x0:x1]>thr) if mode=='d' else (L[y0:y1,x0:x1]<thr)
    if grow>0: sub=cv2.dilate(sub,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*grow+1,2*grow+1)))
    return sub
mP=np.zeros((H,Wd),np.uint8); mS=np.zeros((H,Wd),np.uint8)
for b,t,g in [((305,50,462,102),22,4),((312,132,458,168),22,4),((312,256,417,282),14,3),((318,283,417,316),22,4)]:
    mP|=box_mask(b,t,g)
mP[:, 422:]=0 if False else mP[:, 422:]
for b in [(417,258,450,282),(417,284,450,316)]:
    mS|=box_mask(b,118,3,'L')
mS[:, :416]=0
for (ya,yb) in [(266,283),(286,302),(305,320)]:
    mP|=box_mask((57,ya,94,yb),12,2); mP|=box_mask((99,ya,202,yb),12,2)
mP[265:321,95:98]=1
mP[282:287,92:101]=1; mP[301:306,92:101]=1
for y in (284,303): mP[y,:93]=0; mP[y,101:208]=0
mP[:266,48:208]=0; mP[319:,48:208]=0
# the 3DS texture is ETC1: every 4x4 block that touched JP ink carries a slightly darker base colour, so the fill must
# cover whole blocks on the cover or a faint pill remains around the old lettering
def blocks(mk,x0):
    out=mk.copy()
    for y in range(0,H,4):
        for x in range(x0,Wd,4):
            if mk[y:y+4,x:x+4].any(): out[y:y+4,x:x+4]=1
    return out
mP[:,300:]=blocks(mP,300)[:,300:]
mS=blocks(mS,416)
mS[:,:416]=0
# junction row-line pixels get interpolated, not smooth-filled
junc=np.zeros((H,Wd),np.uint8); junc[284,93:101]=1; junc[303,93:101]=1
mP[junc>0]=0
# valid pixels for the smooth fill: not masked, not seal, not rules/lines
seal=((jp[:,:,0].astype(int)-jp[:,:,2].astype(int))>60); z=np.zeros_like(seal); z[250:322,408:490]=True; seal&=z
seal=cv2.dilate(seal.astype(np.uint8),np.ones((5,5),np.uint8))>0
mP[250:,418:]=0
valid=np.ones((H,Wd),bool); valid&=~(mP>0); valid&=~(mS>0); valid&=~seal
valid[110:124,:]=False                     # ornament rule
for ya,yb in [(262,266),(282,287),(301,306),(319,324)]: valid[ya:yb,48:208]=False   # box frame and row lines
valid[:,93:101]=np.where(np.arange(H)[:,None]>=262, False, valid[:,93:101])           # divider column band
# also keep fills away from the cover frame
valid[:, :280]=valid[:, :280]&(np.arange(Wd)[None,:280]<270) | False if False else valid[:, :280]
img=jp.astype(np.float32)
res=img.copy(); filled=np.zeros((H,Wd),bool)
tgt=mP>0
for sg in [('a',8),('a',16),('a',32),('i',6),('i',12),('i',24),('i',48)]:
    V=valid.astype(np.float32)
    gb=(lambda a: cv2.GaussianBlur(a,(0,0),sg[1],sigmaY=0.6)) if sg[0]=='a' else (lambda a: cv2.GaussianBlur(a,(0,0),sg[1]))
    den=gb(V)
    ok=tgt&~filled&(den>0.04)
    for c in range(3):
        num=gb(img[:,:,c]*V)
        res[:,:,c][ok]=(num/np.maximum(den,1e-6))[ok]
    filled|=ok
assert (tgt&~filled).sum()==0
# interpolate row lines across the junction gaps
for y in (284,303):
    a=img[y,92]; b=img[y,101]
    for x in range(93,101):
        t=(x-92)/9.0; res[y,x]=a*(1-t)+b*t
out=np.clip(np.round(res),0,255).astype(np.uint8)
Image.fromarray(out).save(W+r'\erased_paper.png')
# seal strip: LaMa, with context restricted to the seal
out2=lama_gpu.inpaint(out,mS,(410,252,486,320),scale=2,clip=(404,248,490,324))
Image.fromarray(out2).save(W+r'\erased.png')
tot=(mP>0)|(mS>0)|(junc>0)
np.save(W+r'\erase_mask.npy',tot)
diff=(np.abs(out2.astype(int)-jp.astype(int)).sum(-1)>0)
print('mask px',int(tot.sum()),'changed',int(diff.sum()),'changed outside mask',int((diff&~tot).sum()))
