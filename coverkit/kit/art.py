"""Original CPU-only visual heuristics. MIT; see SUBJECT-LICENSE.txt. No weights."""
import cv2 as cv
import numpy as np
from PIL import Image

def logo_canvas(im):
    if im.size==(112,64):return im
    if im.width!=im.height or im.width<64: raise ValueError('Use square RGBA >=64 or 112x64')
    a=Image.new('RGBA',(112,64))
    a.paste(im.resize((64,64),Image.Resampling.LANCZOS),(0,0))
    return a

GLOW_MIN=68
GLOW_SPREAD=29

def shade(im,j,font):
    mode=j.get('shading','local' if 'storyId' in j else 'legacy')
    if mode=='legacy':return im,dict(mode=mode)
    if mode not in ('minimum','local','glow'): raise ValueError('Unknown shading mode')
    rgb=np.asarray(im)
    masks=[]
    for text,y in zip(j['lines'],(1162,1338)):
        m=font.ink(text,j['fontPx'])
        w,h=m.size
        if w>952 or h>164: return im,dict(mode=mode,overflow=True)
        x,y0=1016-w,y-h//2
        pixels=rgb[y0:y0+h,x:1016][np.asarray(m)>=230]
        if not len(pixels): raise ValueError('No solid ink')
        masks.append((x,y0,w,h,pixels,m))
    # Identical RGB rounding and luminance formula to the validator.
    c=np.arange(256)/255.
    lut=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
    def enough(percent):
        table=lut[np.rint(np.arange(256)*(1-percent/100)).astype(int)]
        for _,_,_,_,pix,_ in masks:
            ratio=1.05/(.05+table[pix]@[.2126,.7152,.0722])
            if np.percentile(ratio,5)<4.5: return False
        return True
    lo,hi=-1,100
    while hi-lo>1:
        mid=(lo+hi)//2
        if enough(mid): hi=mid
        else: lo=mid
    y,x=np.ogrid[0:1920,0:1080]
    if mode=='minimum':
        weight=np.clip((y-944)/136,0,1)
    elif mode=='glow':
        # A subtle highlight that hugs the letters (Mohammad, 20 Dec 2026): the glyphs' own shape, widened and
        # softened, darkened at least GLOW_MIN percent so the line reads on pale or busy art; the picture outside
        # the letters' immediate surround is untouched.
        ink=np.zeros((1920,1080),'float32')
        for u,v,w,h,_,m in masks:
            ink[v:v+h,u:u+w]=np.maximum(ink[v:v+h,u:u+w],np.asarray(m,'float32')/255)
        soft=cv.GaussianBlur(cv.dilate(ink,np.ones((GLOW_SPREAD,GLOW_SPREAD),"uint8")),(0,0),GLOW_SPREAD*0.7)
        weight=np.clip(np.maximum(soft/max(float(soft.max()),1e-6)*1.8,ink),0,1)
        hi=min(85,max(hi,GLOW_MIN))
    else:
        weight=0
        for u,v,w,h,_,_ in masks:
            dx=np.maximum(0,np.maximum(u-x,x-u-w))
            dy=np.maximum(0,np.maximum(v-y,y-v-h))
            t=np.clip(1-np.hypot(dx/90,dy/58),0,1)
            weight=np.maximum(weight,t*t*(3-2*t))
    frame=np.rint(rgb*(1-weight[...,None]*(hi/100))).astype('uint8')
    return Image.fromarray(frame),dict(mode=mode,opacityPercent=hi)

def salient(plate,targets):
    # Detect distinct contrast islands on the profile crop, not in a preselected target.
    a=cv.resize(np.asarray(plate)[240:1680],(270,360),interpolation=cv.INTER_AREA)
    lab=cv.cvtColor(a,cv.COLOR_RGB2LAB).astype('float32')
    soft=cv.GaussianBlur(lab,(0,0),2)
    border=np.concatenate([soft[:12].reshape(-1,3),soft[-12:].reshape(-1,3),
                           soft[:,:12].reshape(-1,3),soft[:,-12:].reshape(-1,3)])
    dist=np.linalg.norm(soft-np.median(border,axis=0),axis=2)
    detail=np.linalg.norm(soft-cv.GaussianBlur(soft,(0,0),12),axis=2)
    heat=.72*dist+.28*detail
    cut=max(18.,float(heat.mean()+.85*heat.std()))
    binary=cv.morphologyEx((heat>cut).astype('uint8'),cv.MORPH_CLOSE,np.ones((7,7),'uint8'))
    n,labels,stats,_=cv.connectedComponentsWithStats(binary)
    regions=[]
    for i in range(1,n):
        x,y,w,h,area=map(int,stats[i])
        if min(w,h)<10 or area<240:continue
        score=float(heat[labels==i].mean()-np.median(heat))
        mass=area*max(0,score)
        regions.append((mass,score,area/(w*h),[x*4,240+y*4,w*4,h*4]))
    regions.sort(reverse=True)
    result=[]
    count=len(targets)
    for mass,density,fill,r in regions[:count]:
        other=regions[count][0] if len(regions)>count else 0
        separation=mass/(mass+other+1e-6)
        confidence=min(1.,density/65)*min(1.,fill/.60)*separation
        result.append(dict(box=r,confidence=round(confidence,4)))
    result.sort(key=lambda item:-(item['box'][0]+item['box'][2]/2))
    def inside(r,z):
        x,y,w,h=r; u,v,s,t=z
        return x>=u and y>=v and x+w<=u+s and y+h<=v+t
    ok=len(result)==count and all(i['confidence']>=.78 and inside(i['box'],z) for i,z in zip(result,targets))
    return dict(method='LAB-local-v1',accepted=ok,candidates=result)
