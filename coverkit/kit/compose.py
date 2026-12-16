"""Reference overlay composer for an already cropped, shaded RGB plate. Never grants approval."""
import sys, subprocess, argparse
from pathlib import Path
from PIL import Image, ImageDraw
from preflight import ROOT,parse,ink
from fit import style,copy_errors
from art import shade, logo_canvas

def compose(path):
    path=Path(path)
    j=parse(path.read_bytes())
    def loc(k): return path.parent/j[k]
    subprocess.run(['node',str(ROOT/'validate-cover.cjs'),str(loc('layoutFile'))],check=True,capture_output=True)
    spec=parse(loc('layoutFile').read_bytes())
    if j['layout'] not in spec['layouts']: raise ValueError('layout')
    h=spec['headline']
    font,table,_=style(j,path)
    if len(j['lines'])!=2 or j['fontPx'] not in h['fontPxTry']: raise ValueError('headline')
    if copy_errors(j['lines']):raise ValueError('Arabic word first on both lines; no opening question')
    im,_=shade(Image.open(loc('plate')).copy(),j,font)
    with Image.open(loc('logo')) as source:
        if source.format=='JPEG' and source.mode=='RGB' and source.size==(400,400) and source.getexif().get(274,1)==1:
            logo=logo_canvas(source.convert('RGBA'))
        else:logo=logo_canvas(source.copy())
    if im.mode!='RGB' or im.size!=(1080,1920) or logo.mode!='RGBA' or logo.size!=(112,64):
        raise ValueError('Bad plate or logo dimensions/mode')
    band=spec['brand']
    im.paste(logo,tuple(band['logoContain'][:2]),logo)
    b=j['badge']
    if table.get(b['text'])!=[b['background'],b['foreground']]:
        raise ValueError('badge')
    x,y,w,t=band['category']
    ImageDraw.Draw(im).rounded_rectangle((x,y,x+w-1,y+t-1),13,b['background'])
    def put(a,x,y,color):
        im.paste(color,(x,y,x+a.width,y+a.height),a)
    label=font.badge(b['text'])
    if label.width>w or label.height>t: raise ValueError('badge overflow')
    put(label,x+w//2-label.width//2,y+t//2-label.height//2,b['foreground'])
    if len(j['lines'])!=2 or j['fontPx'] not in h['fontPxTry']: raise ValueError('headline')
    for text,(x,y,w,t) in zip(j['lines'],h['lineBoxes']):
        a=font.ink(text,j['fontPx'])
        if a.width>w or a.height>t: raise ValueError('headline overflow; revise job')
        put(a,x+w-a.width,y+t//2-a.height//2,h['color'])
    return im

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('job',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    im=compose(args.job)
    with args.output.open('xb') as f: im.save(f,'PNG')
