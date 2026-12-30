"""Text layers of the two year videos (card adv-20261230-to-p1-two-year-videos), drawn with the house font. Branch only."""
import os,sys
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); T=os.path.join(HERE,'..','..','templates'); sys.path.insert(0,HERE)
from data import V,UNDATED
AR=dict(direction='rtl',language='ar')
def F(w,s): return ImageFont.truetype(os.path.join(os.environ['DUBAI_FONTS'],f'Dubai-{w}.ttf'),s)
NAVY,LAV,GOLD,INK,GREEN=(0x14,0x13,0x32),(0xA5,0xA3,0xFF),(0xFF,0xC8,0x3D),(0xF4,0xF3,0xFF),(0x3D,0xDC,0x97)
# ---------- text
def fit(t,w,sizes,room,**k):
    for s in sizes:
        f=F(w,s)
        if f.getlength(t,**k)<=room: return f
    raise SystemExit(f'text too wide: {t}')
PX,PW=96,814                                            # the plate stays inside the safe zone
def rgba(im): return im
def plate(year,g):
    k,name,when,info,_=g; ph=246
    im=Image.new('RGBA',(PW+20,ph+20),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((10,10,PW+9,ph+9),38,fill=GOLD+(255,)); d.rounded_rectangle((0,0,PW-1,ph-1),38,fill=NAVY+(255,)); c=PW/2
    d.text((c,58),name,font=fit(name,'Bold',range(68,41,-2),PW-70),fill=INK,anchor='mm')
    f=F('Bold',46); w=f.getlength(when,**AR)+56; col=LAV if k in UNDATED else GOLD
    d.rounded_rectangle((c-w/2,98,c+w/2,166),34,fill=col+(255,)); d.text((c,131),when,font=f,fill=NAVY,anchor='mm',**AR)
    if isinstance(info,list): t='  ·  '.join(info); d.text((c,203),t,font=fit(t,'Medium',range(44,37,-1),PW-60),fill=INK,anchor='mm')
    else: d.text((c,203),info,font=fit(info,'Medium',range(46,35,-1),PW-60,**AR),fill=INK,anchor='mm',**AR)
    return rgba(im)
def head(year):
    v=V[year]; im=Image.new('RGBA',(984,84),(0,0,0,0)); d=ImageDraw.Draw(im)
    mk=Image.open(os.path.join(T,'digi-mark.jpg')).convert('RGB').resize((144,144),Image.LANCZOS); mm=Image.new('L',(144,144),0); ImageDraw.Draw(mm).ellipse((2,2,141,141),fill=255)
    im.paste(mk.resize((72,72),Image.LANCZOS),(48,6),mm.resize((72,72),Image.LANCZOS))
    d.text((132,42),'ديجيتال لاونج',font=F('Bold',36),fill=NAVY,anchor='lm',**AR)
    f=F('Bold',42); w=f.getlength('دليل',**AR)+44; x=984-48
    d.rounded_rectangle((x-w,10,x,74),20,fill=GREEN+(255,)); d.text((x-w/2,41),'دليل',font=f,fill=NAVY,anchor='mm',**AR); x-=w+18
    f=F('Bold',50); t=f'{v["title"][0]} {year}'; w=f.getlength(t,**AR)
    d.text((x+1,43),t,font=f,fill=NAVY,anchor='rm',**AR)
    return rgba(im)
def big(year,rows,last=False):
    """The cover headline and the closing question, in the plate's place."""
    v=V[year]; ph=360 if last else 330; im=Image.new('RGBA',(PW+20,ph+20),(0,0,0,0)); d=ImageDraw.Draw(im); c=PW/2
    d.rounded_rectangle((10,10,PW+9,ph+9),44,fill=GOLD+(255,)); d.rounded_rectangle((0,0,PW-1,ph-1),44,fill=NAVY+(255,))
    if not last:
        f=F('Bold',118); a,b=v['title']; wa,wb=f.getlength(a,**AR),f.getlength(b); gap=30; x=c+(wa+wb+gap)/2
        d.text((x,118),a,font=f,fill=INK,anchor='rm',**AR); d.text((x-wa-gap,118),b,font=f,fill=GOLD,anchor='rm')
        t=v['hook']; d.text((c,248),t,font=fit(t,'Bold',range(62,43,-2),PW-60,**AR),fill=INK,anchor='mm',**AR)
    else:
        t=v['ask']; d.text((c,78),t,font=fit(t,'Bold',range(76,50,-2),PW-60,**AR),fill=GOLD,anchor='mm',**AR)
        d.text((c,158),'اللقطات من العروض الرسمية',font=F('Bold',38),fill=INK,anchor='mm',**AR)
        names=list(dict.fromkeys(g[4] for g in v['games']))
        for z in range(36,27,-1):                       # the publishers, as large as four rows allow
            f=F('Medium',z); L=[]; cur=''
            for n in names:
                q=(cur+' · '+n) if cur else n
                if f.getlength(q)>PW-44: L.append(cur); cur=n
                else: cur=q
            L.append(cur)
            if len(L)<=4: break
        assert len(L)<=4,L
        for i,l in enumerate(L): d.text((c,(208 if len(L)<4 else 201)+i*38),l,font=f,fill=(0xDC,0xDB,0xF2),anchor='mm')
    return rgba(im)

if __name__=='__main__':
    out=sys.argv[1]; os.makedirs(out,exist_ok=True)
    for y in V:
        for g in V[y]['games']: plate(y,g).save(f'{out}/{y}-{g[0]}.png')
        head(y).save(f'{out}/{y}-head.png'); big(y,0).save(f'{out}/{y}-cover.png'); big(y,0,True).save(f'{out}/{y}-close.png')
    print('OK layers')
