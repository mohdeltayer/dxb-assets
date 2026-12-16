"""Offline v1 cover gate. Usage: python preflight.py job.json [--out diagnostics]"""
import os
os.environ.setdefault("OPENCV_LOG_LEVEL","ERROR")
import argparse, hashlib, io, json, subprocess, sys
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageColor, features
from fontTools.ttLib import TTFont
from functools import lru_cache
import unicodedata
from fit import style,copy_errors
from art import shade,logo_canvas,salient

ROOT=Path(__file__).resolve().parent
def parse(data):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('Duplicate field: '+k)
            result[k]=v
        return result
    def reject(v): raise ValueError('Invalid number: '+v)
    return json.loads(data,object_pairs_hook=pairs,parse_constant=reject)

@lru_cache
def cmap():
    with TTFont(ROOT/'Arabic.ttf') as f: return set(f.getBestCmap())

def check_text(t):
    if not isinstance(t,str) or not t.strip() or len(t)>128: raise ValueError('Invalid line')
    isolate=False
    for c in t:
        if c=='\u2066' and not isolate: isolate=True
        elif c=='\u2069' and isolate: isolate=False
        elif ord(c) not in cmap() or unicodedata.category(c) in {'Cc','Cf','Zl','Zp'}:
            raise ValueError(f'Unsupported glyph or control U+{ord(c):04X}')
    if isolate or not any(c.isalnum() for c in t): raise ValueError('Invalid text or bidi isolation')
def sha(data):
    return hashlib.sha256(data).hexdigest()

def fits(a,b):
    x,y,w,h=a
    u,v,s,t=b
    return w>0 and h>0 and u<=x and v<=y and x+w<=u+s and y+h<=v+t

def hits(a,b):
    x,y,w,h=a
    u,v,s,t=b
    return x<u+s and u<x+w and y<v+t and v<y+h

def ink(text,size):
    check_text(text)
    if not isinstance(text,str) or not text.strip() or len(text)>128 or any(ord(c)<32 for c in text):
        raise ValueError("Expected one nonempty line, at most 128 characters")
    font=ImageFont.truetype(str(ROOT/'Arabic.ttf'),size)
    font.set_variation_by_axes([900,100])
    if font.getlength(text,direction='rtl',language='ar')>1800:
        raise ValueError('Oversized text input')
    a=Image.new('L',(2400,600))
    ImageDraw.Draw(a).text((2250,300),text,255,font=font,direction='rtl',language='ar',anchor='rm')
    if not a.getbbox(): raise ValueError('Empty text mask')
    return a.crop(a.getbbox())

def contrast(rgb):
    c=rgb.astype(float)/255
    lum=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4) @ [.2126,.7152,.0722]
    return 1.05/(lum+.05)

def detect(plate):
    detector=cv.FaceDetectorYN.create(str(ROOT/'yunet.onnx'),'',(900,1600),.60)
    frame=cv.resize(cv.cvtColor(np.asarray(plate),cv.COLOR_RGB2BGR),(900,1600))
    rows=detector.detect(frame)[1]
    result=[]
    for f in ([] if rows is None else rows):
        x,y,w,h=f[:4]*1.2
        box=[int(np.floor(x)),int(np.floor(y)),int(np.ceil(x+w)-np.floor(x)),int(np.ceil(y+h)-np.floor(y))]
        result.append(dict(box=box,score=float(f[-1]),eyes=[round(float(z)) for z in (f[4:6]+f[6:8])*.6]))
    return sorted(result,key=lambda r:-r['eyes'][0])

def evaluate(jobpath,out=None):
    jobpath=Path(jobpath)
    raw=jobpath.read_bytes()
    job=parse(raw)
    problems=[]
    report={'version':'1.3','issues':problems,'hashes':{'job':sha(raw)}}
    for resource in ('Arabic.ttf','yunet.onnx','badges.json','validate-cover.cjs','preflight.py','release.py','demo-hashes.json','fit.py','art.py','approval.py','delivery.py','compose.py'):
        report['hashes'][resource]=sha((ROOT/resource).read_bytes())
    def issue(code,detail,level='BLOCK'):
        problems.append(dict(code=code,detail=detail,level=level))
    def finish():
        state='BLOCK' if any(x['level']=='BLOCK' for x in problems) else 'REVIEW' if problems else 'PASS'
        report.update(status=state,exitCode={'PASS':0,'BLOCK':1,'REVIEW':3}[state])
        return report
    def read(key):
        data=(jobpath.parent/job[key]).read_bytes()
        report['hashes'][key]=sha(data)
        return data
    cfg=read('layoutFile')
    check=subprocess.run(['node',str(ROOT/'validate-cover.cjs'),'-','--json'],input=cfg,capture_output=True,timeout=15)
    if check.returncode:
        if check.returncode!=1: raise ValueError('Layout input or Node error: '+check.stdout.decode()[:500])
        issue('LAYOUT',json.loads(check.stdout)['errors'])
        return finish()
    spec=parse(cfg)
    mode=job['layout']
    layout=spec['layouts'][mode]
    H=spec['headline']
    if (H['font'],H['weight'],H['color'])!=('Noto Sans Arabic',900,'#FFFFFF'):
        issue('TYPOGRAPHY','Unsupported v1 headline style')
    if not features.check('raqm'): raise RuntimeError('Pillow with RAQM required')
    def load(key,size,mode):
        im=Image.open(io.BytesIO(read(key)))
        if key=='logo' and im.format=='JPEG' and im.mode=='RGB' and im.size==(400,400) and im.getexif().get(274,1)==1:
            return im.convert('RGBA')
        square=key=='logo' and im.width==im.height and 64<=im.width<=4096
        if im.format!='PNG' or im.mode!=mode or (im.size!=size and not square) or im.n_frames!=1 or im.getexif().get(274,1)!=1 or 'transparency' in im.info:
            raise ValueError(f'{key}: expected static {mode} PNG {size}, no rotation')
        im.load()
        return im
    plate=load('plate',(1080,1920),'RGB')
    still=load('still',(1080,1920),'RGB')
    logo=logo_canvas(load('logo',(112,64),'RGBA'))
    alpha=np.asarray(logo.getchannel('A'))
    if (alpha>=192).sum()<128: issue('LOGO_EMPTY','Insufficient visible mark')
    if np.std(np.asarray(plate.crop((0,550,1080,940))).astype(float),axis=(0,1)).max()<4:
        issue('FLAT_ART','No significant visual variation in subject band','REVIEW')
    font,palette,tableHash=style(job,jobpath)
    report['hashes'].update(activeFont=font.digest,activeTable=tableHash)
    if type(job['fontPx'])!=int or job['fontPx'] not in H['fontPxTry']: raise ValueError('Unsupported font size')
    if not isinstance(job['lines'],list) or len(job['lines'])!=2: raise ValueError('Two approved lines required')
    if any('{' in t or '}' in t for t in job['lines']):
        issue('UNFILLED_PATTERN','A headline contains unfilled placeholders')
        return finish()
    for reason in copy_errors(job['lines']):issue(reason,'Use an Arabic opening word; never open with a question')
    shaded,report['shading']=shade(plate,job,font)
    expected=shaded.copy()
    expected.paste(logo,(64,480),logo)
    badge=job['badge']
    if palette.get(badge['text'])!=[badge['background'],badge['foreground']]:
        issue('BADGE_POLICY','Unknown badge or unapproved colours')
        return finish()
    a,b=contrast(np.array([ImageColor.getrgb(badge[k]) for k in ('background','foreground')]))
    report['badgeContrast']=round(float(max(a,b)/min(a,b)),2)
    if max(a,b)/min(a,b)<4.5: issue('BADGE_CONTRAST','Below 4.5')
    ImageDraw.Draw(expected).rounded_rectangle((736,480,1015,543),radius=13,fill=badge['background'])
    label=font.badge(badge['text'])
    if label.width>280 or label.height>64: issue('BADGE_FIT','Badge text overflows')
    else: expected.paste(badge['foreground'],(876-label.width//2,512-label.height//2,876-label.width//2+label.width,512-label.height//2+label.height),label)
    report['lines']=[]
    report['wordCount']=sum(len(t.split()) for t in job['lines'])
    if not 3<=report['wordCount']<=9: issue('WORD_COUNT','Outside 3–9 word range','REVIEW')
    for i,text in enumerate(job['lines']):
        mask=font.ink(text,job['fontPx'])
        w,h=mask.size
        x,y=H['inkRightX']-w,H['inkCenterY'][i]-h//2
        r=[x,y,w,h]
        if not fits(r,H['lineBoxes'][i]):
            issue('TEXT_OVERFLOW',dict(line=i+1,box=r))
            continue
        bounds=(x,y,x+w,y+h)
        expected.paste('white',bounds,mask)
        core=np.asarray(mask)>=230
        if not core.any(): raise ValueError('No opaque text')
        ratios=contrast(np.asarray(shaded.crop(bounds))[core])
        p05=float(np.percentile(ratios,5))
        report['lines'].append(dict(box=r,contrastP05=round(p05,2)))
        if p05<4.5: issue('LOW_CONTRAST',dict(line=i+1,p05=p05))
    delta=np.any(np.asarray(still)!=np.asarray(expected),axis=2)
    report['unexpectedPixels']=int(delta.sum())
    if delta.any():
        issue('PIXEL_MISMATCH',dict(count=int(delta.sum()),bounds=Image.fromarray(delta).getbbox()))
    raw_faces=detect(plate)
    subjects,diagnostic=select_faces(raw_faces)
    report['ignoredDetections']=diagnostic
    report['detections']=subjects
    boxes=[]
    targets=[layout['detailContain']] if mode=='scene' else layout['faceContain']
    auto=False
    if not subjects:
        report['saliency']=salient(plate,targets)
        auto=report['saliency']['accepted'] and 'approvedDetail' not in job
    if auto:
        boxes=[c['box'] for c in report['saliency']['candidates']]
    elif mode=='scene':
        if subjects: issue('UNEXPECTED_FACE','Check scene classification','REVIEW')
        roi=job.get('approvedDetail',{})
        if not isinstance(roi.get('reviewer'),str) or not roi['reviewer'].strip() or roi.get('plateSha256')!=report['hashes']['plate']:
            issue('DETAIL_UNVERIFIED','Require approved detail for this exact plate','REVIEW')
        else:
            r=roi['box']
            if len(r)!=4 or not all(type(v)==int for v in r): raise ValueError('Bad detail coordinates')
            boxes.append(r)
            if not fits(r,layout['detailContain']): issue('DETAIL_OUTSIDE',r)
            elif min(r[2:])<32: issue('DETAIL_TOO_SMALL',r,'REVIEW')
            else:
                x,y,w,h=r
                if np.asarray(plate.crop((x,y,x+w,y+h)).convert('L')).std()<5:
                    issue('DETAIL_FLAT',r,'REVIEW')
    else:
        if len(subjects)!=len(layout['faceContain']): issue('FACE_COUNT','Wrong or uncertain subject count','REVIEW')
        for i,f in enumerate(subjects):
            r=f['box']
            boxes.append(r)
            if f['score']<.80: issue('LOW_CONFIDENCE',r,'REVIEW')
            if len(subjects)==len(layout['faceContain']):
                if not fits(r,layout['faceContain'][i]): issue('FACE_OUTSIDE',r)
                if any(abs(a-b)>t for a,b,t in zip(f['eyes'],layout['eyeTargets'][i],[90,50])):
                    issue('EYE_POSITION',f['eyes'],'REVIEW')
        if mode=='duo' and len(boxes)==2:
            areas=[w*h for x,y,w,h in boxes]
            if max(areas)>1.5*min(areas): issue('FACE_BALANCE',areas,'REVIEW')
            if abs(subjects[0]['eyes'][1]-subjects[1]['eyes'][1])>100: issue('EYE_LEVEL',boxes)
    forbidden={**spec['keepClear'],'logo':spec['brand']['logoContain'],'badge':spec['brand']['category'],'headline':H['box']}
    for r in boxes:
        if not fits(r,spec['grid']): issue('CROPPED_SUBJECT',r)
        for name,z in forbidden.items():
            if hits(r,z): issue('OCCLUSION',dict(region=name,subject=r))
    if out:
        out=Path(out)
        out.mkdir(exist_ok=True,parents=True)
        tile=still.crop((0,240,1080,1680))
        for w in (120,130,150): tile.resize((w,round(w*4/3)),Image.Resampling.LANCZOS).save(out/f'grid-{w}.png')
        diag=still.copy()
        draw=ImageDraw.Draw(diag)
        for rs,color in [(forbidden.values(),'#ff4259'),(boxes,'#00ffbf')]:
            for x,y,w,h in rs: draw.rectangle((x,y,x+w-1,y+h-1),outline=color,width=4)
        diag.save(out/'regions.png')
        Image.fromarray(delta).save(out/'mismatch.png')
    return finish()

def select_faces(rows):
    usable=[]; ignored=[]
    for f in rows:
        if f['score']<.80 or min(f['box'][2:])<64:
            ignored.append(dict(f,reason='weak' if f['score']<.80 else 'small'))
        else: usable.append(f)
    return usable,ignored

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job')
    parser.add_argument('--out')
    args=parser.parse_args()
    try: result=evaluate(args.job,args.out)
    except Exception as exc: result=dict(status='ERROR',exitCode=2,error=str(exc))
    print(json.dumps(result,ensure_ascii=False))
    sys.exit(result['exitCode'])
