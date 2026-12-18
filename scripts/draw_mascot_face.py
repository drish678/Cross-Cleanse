import numpy as np, cv2, cairocffi as cairo
W=760
a=np.fromfile('blob.rgba',np.uint8).reshape(W,W,4).copy()
surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,W); ctx=cairo.Context(surf)
navy=(0x1F/255,0x2C/255,0x4E/255)
cx,cy=W*0.5,W*0.50
for ex in (-34,34):
    ctx.save(); ctx.translate(cx+ex,cy); ctx.scale(1,1.35); ctx.arc(0,0,9,0,6.2832); ctx.restore()
    ctx.set_source_rgb(*navy); ctx.fill()
    ctx.arc(cx+ex-3,cy-5,3.2,0,6.2832); ctx.set_source_rgba(1,1,1,.9); ctx.fill()
ctx.set_line_width(6.5); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgb(*navy)
ctx.arc(cx,cy+18,16,0.6,3.1416-0.6); ctx.stroke()
for ex in (-68,68):
    g=cairo.RadialGradient(cx+ex,cy+30,0,cx+ex,cy+30,30); g.add_color_stop_rgba(0,1,.55,.65,.0); g.add_color_stop_rgba(1,1,.55,.65,0)
    ctx.set_source(g); ctx.arc(cx+ex,cy+30,30,0,6.2832); ctx.fill()
surf.flush()
face=np.frombuffer(surf.get_data(),np.uint8).reshape(W,W,4)
fa=face[...,3:4].astype(np.float32)/255
frgb=face[...,[2,1,0]].astype(np.float32)/np.maximum(fa,1e-3)/255
ba=a[...,3:4].astype(np.float32)/255; brgb=a[...,:3].astype(np.float32)/255
oa=fa+ba*(1-fa); orgb=(frgb*fa+brgb*ba*(1-fa))/np.maximum(oa,1e-3)
out=np.dstack([np.clip(orgb,0,1)*255,oa*255]).astype(np.uint8)
def save(name,arr): cv2.imwrite(name,cv2.cvtColor(arr,cv2.COLOR_RGBA2BGRA))
save('mascot.png',out)
save('bubble.png',np.fromfile('bubble.rgba',np.uint8).reshape(400,400,4))
save('lens.png',np.fromfile('lens.rgba',np.uint8).reshape(600,700,4))
bg=np.full((W,W,3),[246,244,241],np.float32)
prev=(np.clip(orgb,0,1)*255*oa+bg*(1-oa)).astype(np.uint8)
cv2.imwrite('mascot-prev.png',cv2.cvtColor(prev,cv2.COLOR_RGB2BGR))
