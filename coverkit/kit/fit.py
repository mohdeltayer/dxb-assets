"""Measure the actual visible ink before loading any artwork."""
import argparse,json,sys,hashlib,io,unicodedata,colorsys
import re
from pathlib import Path
from functools import lru_cache
from fontTools.ttLib import TTFont
from PIL import Image,ImageDraw,ImageFont,ImageColor,features
ROOT=Path(__file__).resolve().parent
DEFAULT=ROOT/'Arabic.ttf'
LADDER=(112,108,104,100,96)

def copy_errors(lines):
    reasons=[]
    for n,text in enumerate(lines,1):
        s=text.strip()
        if not s or not unicodedata.category(s[0]).startswith('L') or 'ARABIC' not in unicodedata.name(s[0],''):
            reasons.append('ARABIC_FIRST_'+str(n))
    if lines and ('؟' in lines[0] or '?' in lines[0] or re.match(r'^\s*(هل|لماذا|كيف|متى|أين|ماذا)\s',lines[0])):
        reasons.append('OPENING_QUESTION')
    return reasons

def deskfit(font,lines):
    measurement=font.fit(lines)
    measurement['copyErrors']=copy_errors(lines)
    if measurement['copyErrors']:measurement.update(status='BLOCK',exitCode=1)
    return measurement

@lru_cache(maxsize=8)
def glyphs(data):
    with TTFont(io.BytesIO(data)) as f:
        return set(f.getBestCmap())

class Type:
    def __init__(self,path=DEFAULT):
        if not features.check('raqm'): raise RuntimeError('RAQM required')
        self.data=Path(path).read_bytes()
        self.digest=hashlib.sha256(self.data).hexdigest()
        self.chars=glyphs(self.data)
        self.noto=self.data==DEFAULT.read_bytes()
    def ink(self,text,size,narrow=False):
        if not isinstance(text,str) or not 0<len(text)<=128 or not any(c.isalnum() for c in text):
            raise ValueError('Invalid line')
        isolate=False
        for c in text:
            if c=='\u2066' and not isolate: isolate=True
            elif c=='\u2069' and isolate: isolate=False
            elif ord(c) not in self.chars or unicodedata.category(c) in {'Cc','Cf','Zl','Zp'}:
                raise ValueError(f'Unsupported glyph or control U+{ord(c):04X}')
        if isolate: raise ValueError('Unbalanced LTR isolate')
        f=ImageFont.truetype(io.BytesIO(self.data),size)
        if self.noto: f.set_variation_by_axes([800,62] if narrow else [900,100])
        opts=dict(font=f,direction='rtl',language='ar',anchor='rm')
        x,y,r,b=ImageDraw.Draw(Image.new('L',(1,1))).textbbox((0,0),text,**opts)
        if not 0<r-x<32000 or not 0<b-y<1024: raise ValueError('Abnormal glyph metrics')
        mask=Image.new('L',(r-x+32,b-y+32))
        ImageDraw.Draw(mask).text((16-x,16-y),text,255,**opts)
        if not mask.getbbox(): raise ValueError('No ink')
        return mask.crop(mask.getbbox())
    def badge(self,text):
        m=self.ink(text,40)
        if m.width>280 and self.noto: m=self.ink(text,40,True)
        if m.width>280 or m.height>64: raise ValueError(f'Badge overflows at 40 px: {text} {m.size}')
        return m
    def fit(self,lines):
        if not isinstance(lines,list) or len(lines)!=2: raise ValueError('Exactly two lines')
        if any('{' in s or '}' in s for s in lines): raise ValueError('Unresolved placeholders')
        for px in LADDER:
            rows=[]
            for s in lines:
                w,h=self.ink(s,px).size
                rows.append(dict(width=w,height=h,overflowX=max(w-952,0),overflowY=max(h-164,0)))
            ok=all(not (r['overflowX'] or r['overflowY']) for r in rows)
            if ok: break
        return dict(status='PASS' if ok else 'BLOCK',exitCode=0 if ok else 1,
                    fontSha256=self.digest,fitSize=px if ok else None,measuredAt=px,lines=rows)

def luminance(c):
    rgb=ImageColor.getrgb(c)
    if len(rgb)!=3: raise ValueError('Opaque badge colours only')
    h,s,_=colorsys.rgb_to_hsv(*(v/255 for v in rgb))
    if 285<=360*h<=350 and s>.10: raise ValueError('No pink or magenta')
    return sum(k*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)
               for x,k in zip((v/255 for v in rgb),(.2126,.7152,.0722)))

def validate_table(table,font):
    if not isinstance(table,dict) or not table: raise ValueError('Empty badge table')
    results={}
    for t,colors in table.items():
        if not isinstance(colors,list) or len(colors)!=2: raise ValueError('Expected [background,foreground]')
        a,b=sorted(map(luminance,colors))
        ratio=(b+.05)/(a+.05)
        if ratio<4.5: raise ValueError('Badge contrast below 4.5: '+t)
        results[t]=dict(size=list(font.badge(t).size),contrast=round(ratio,3))
    return results

def style(job,path):
    font=Type(path.parent/job['fontPath'] if job.get('fontPath') else DEFAULT)
    tablepath=path.parent/job['badgeTable'] if 'badgeTable' in job else ROOT/('channel-badges.json' if 'storyId' in job else 'badges.json')
    data=tablepath.read_bytes()
    def distinct(pairs):
        if len(dict(pairs))!=len(pairs): raise ValueError('Duplicate badge key')
        return dict(pairs)
    table=json.loads(data,object_pairs_hook=distinct)
    validate_table(table,font)
    return font,table,hashlib.sha256(data).hexdigest()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('lines',nargs='*')
    p.add_argument('--font',default=DEFAULT)
    p.add_argument('--badges')
    a=p.parse_args()
    try:
        font=Type(a.font)
        if a.badges:
            _,table,_=style(dict(fontPath=str(a.font),badgeTable=a.badges),Path('job.json'))
            r=dict(exitCode=0,status='PASS',badges=validate_table(table,font))
        else: r=deskfit(font,a.lines)
    except Exception as e:r=dict(exitCode=2,status='ERROR',error=str(e))
    print(json.dumps(r,ensure_ascii=False,indent=2))
    sys.exit(r['exitCode'])
