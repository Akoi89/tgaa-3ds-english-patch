import numpy as np, sys
from PIL import Image
def analyse(G, tag):
    L=G.astype(float).mean(2); paper=217.0
    T=np.rot90(L,-1); cov=np.clip((paper-T)/(paper-20),0,1)     # text upright; 256 rows (y') x 512 cols (x')
    ink=cov>0.25
    ink[:, :]=ink
    ink[:35,:]=False                    # drop crest zone rows? crest is top right in turned frame at x'>410,y'<100
    ink[:, 400:]=ink[:, 400:] & False if False else ink[:, 400:]
    rs=ink[:, :400].sum(1); rows=np.nonzero(rs>0)[0]
    bands=[]; a=rows[0]; p=rows[0]
    for r in rows[1:]:
        if r-p>2: bands.append((a,p)); a=r
        p=r
    bands.append((a,p))
    print('[%s] text bands (turned rows y\'):'%tag, bands)
    res={}
    for (a,b) in bands:
        if b-a<8: continue
        cols=np.nonzero(ink[a:b+1,:400].any(0))[0]
        gaps=[(int(cols[i]),int(cols[i+1]-cols[i]-1)) for i in range(len(cols)-1) if cols[i+1]-cols[i]-1>=4]
        res[(a,b)]=gaps
        print('   band %d-%d x %d..%d  gaps>=4px (start,width): %s'%(a,b,cols.min(),cols.max(),gaps))
    return res
if __name__=='__main__':
    analyse(np.array(Image.open('g256_used.png')),'downscale')
