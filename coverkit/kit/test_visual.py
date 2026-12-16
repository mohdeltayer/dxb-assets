"""End-to-end tests against real preview files. Run from the kit directory."""
import json,sys,tempfile,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
from preflight import ROOT

def sample(mode):
    j=json.loads((ROOT/'examples'/f'{mode}.json').read_text(encoding='utf8'))
    for k in ['layoutFile','plate','still','logo']:
        j[k]=str((ROOT/'examples'/j[k]).resolve())
    return j

count=0
def check(name,j,status,code=None):
    global count
    fn=tmp/'job.json'
    fn.write_text(json.dumps(j),encoding='utf8')
    p=subprocess.run([sys.executable,str(ROOT/'preflight.py'),str(fn)],capture_output=True,text=True)
    r=json.loads(p.stdout)
    assert p.returncode==r['exitCode']==status,(name,r)
    if code: assert code in [x['code'] for x in r['issues']],(name,r)
    count+=1
    print(name,r['status'])
    return r

def change(j,key,im):
    j[key]=str(tmp/(key+'.png'))
    im.save(j[key])

def repaint(j,plate):
    # Keep the exact original headline, logo and badge over new upper artwork.
    original=Image.open(j['still'])
    art=Image.open(j['plate'])
    import numpy as np
    mask=Image.fromarray(np.any(np.asarray(original)!=np.asarray(art),axis=2))
    still=plate.copy()
    still.paste(original,(0,0),mask)
    change(j,'still',still)
    change(j,'plate',plate)

with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    for m in ['solo','duo','scene']: check(m,sample(m),0)
    j=sample('duo')
    art=Image.open(j['plate'])
    moved=art.copy()
    moved.paste(art.crop((0,170,1080,1050)),(0,0))
    repaint(j,moved)
    result=check('real badge collision',j,1,'OCCLUSION')
    assert result['unexpectedPixels']==0 and any(i['code']=='OCCLUSION' and i['detail']['region']=='badge' for i in result['issues'])
    j=sample('solo')
    a=Image.open(j['still'])
    a.putpixel((10,10),(0,255,0))
    change(j,'still',a)
    assert check('one pixel',j,1,'PIXEL_MISMATCH')['unexpectedPixels']==1
    j=sample('solo')
    j['lines'][0]='خبر مختلف'
    check('wrong words',j,1,'PIXEL_MISMATCH')
    j=sample('solo')
    j['lines'][0]='بطلة جديدة بطلة جديدة'
    check('too wide',j,1,'TEXT_OVERFLOW')
    j=sample('duo')
    a=Image.open(j['plate'])
    ImageDraw.Draw(a).rectangle((0,1080,1079,1420),'white')
    change(j,'plate',a)
    check('washed out',j,1,'LOW_CONTRAST')
    j=sample('solo')
    a=Image.open(j['plate'])
    ImageDraw.Draw(a).rectangle((0,550,1079,1000),'black')
    repaint(j,a)
    check('missing face',j,3,'FACE_COUNT')
    j=sample('scene')
    j['approvedDetail']['plateSha256']='stale'
    check('stale signoff',j,3,'DETAIL_UNVERIFIED')
    j=sample('scene')
    j['approvedDetail']['box']=[200,1020,240,200]
    check('detail cropped',j,1,'DETAIL_OUTSIDE')
    j=sample('solo')
    j['still']='no-such-file.png'
    check('missing PNG',j,2)
    j=sample('solo')
    change(j,'still',Image.new('RGB',(540,960)))
    check('wrong size',j,2)
    j=sample('duo')
    cfg=json.loads(Path(j['layoutFile']).read_text(encoding='utf8'))
    cfg['grid'][1]+=1
    j['layoutFile']=str(tmp/'bad.json')
    Path(j['layoutFile']).write_text(json.dumps(cfg))
    check('coordinate drift',j,1,'LAYOUT')
print(count,'visual tests passed')
