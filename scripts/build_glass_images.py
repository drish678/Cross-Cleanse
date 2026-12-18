import numpy as np, cv2, sys
sys.path.insert(0,'.'); from glow import glow
for n,(h,w) in [('mascot',(760,760)),('bubble',(400,400)),('trio',(600,700))]:
    a=cv2.cvtColor(cv2.imread('mascot.png',cv2.IMREAD_UNCHANGED),cv2.COLOR_BGRA2RGBA) if n=='mascot' else np.fromfile(f'{n}.rgba',np.uint8).reshape(h,w,4)
    pad=int(max(h,w)*.16); a=cv2.copyMakeBorder(a,pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=(0,0,0,0))
    g=glow(a); fa=g[...,3].astype(np.float32)
    yy,xx=np.mgrid[0:g.shape[0],0:g.shape[1]]; edge=np.minimum.reduce([yy,xx,g.shape[0]-1-yy,g.shape[1]-1-xx]).astype(np.float32)
    g[...,3]=(fa*np.clip(edge/(pad*.8),0,1)).astype(np.uint8)    # fade to zero well before the border
    cv2.imwrite(f'{n}-g.png',cv2.cvtColor(g,cv2.COLOR_RGBA2BGRA))
def bg(h,w):
    y,x=np.mgrid[0:h,0:w].astype(np.float32); x=(x/w-.5)
    B=np.array([.975,.95,.92])*np.ones((h,w,1)); return np.clip(B-np.array([.07,.07,.05])*(np.abs(x)[...,None]*2),0,1)
tiles=[]
for n in ['mascot','bubble','trio']:
    a=cv2.cvtColor(cv2.imread(f'{n}-g.png',cv2.IMREAD_UNCHANGED),cv2.COLOR_BGRA2RGBA).astype(np.float32)/255; h,w=a.shape[:2]
    B=bg(h,w); o=a[...,:3]*a[...,3:]+B*(1-a[...,3:]); tiles.append(cv2.resize((o*255).astype(np.uint8),(int(w*500/h),500)))
cv2.imwrite('p6.png',cv2.cvtColor(np.hstack(tiles),cv2.COLOR_RGB2BGR))
