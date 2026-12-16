"""Linux historical replay. No publish action, live render or simulated judge."""
import argparse,csv,json,sys,resource,subprocess,time,tempfile,os
from pathlib import Path

FIELDS='item layout faces_found verdict attempts fit_size seconds peak_mib stage reason'.split()

def worker(src,work,auth):
    from preflight import ROOT,parse,evaluate
    from fit import Type,style,deskfit
    from corrections import run,STEPS
    from compose import compose
    from release import release
    from delivery import verify
    base=work/src.stem
    base.mkdir(parents=True,exist_ok=True)
    row=dict(item=src.stem,attempts=0,stage='input',verdict='ERROR')
    try:
        spec=parse(src.read_bytes())
        story=spec.get('storyId',src.stem)
        def attempt(patch,n):
            row.update(attempts=n,stage='fit',reason='',faces_found='',fit_size='')
            c=spec|patch
            row['layout']=c['layout']
            def path(key,default=None):
                return str((src.parent/c[key]).resolve()) if key in c else str(default)
            font=Type(path('fontPath',ROOT/'Arabic.ttf'))
            ft=deskfit(font,c['lines'])
            row['fit_size']=ft['fitSize'] or ''
            if ft['exitCode']:
                row.update(verdict='BLOCK',reason=json.dumps([ft['copyErrors'],ft['lines']]))
                return 'RETRY'
            j=dict(layoutFile=str(ROOT/'arabic-reel-cover-layouts.json'),storyId=story,layout=c['layout'],
                   lines=c['lines'],fontPx=ft['fitSize'],plate=path('plate',src.with_suffix('.png').resolve()),
                   logo=path('logo',ROOT/'examples/demo-mark.png'),still=f'preview-{n}.png',
                   risk=c.get('risk','routine'),generatorSession=c.get('generatorSession','shadow-only'),
                   shading=c.get('shading','local'))
            for k in ('fontPath','badgeTable'):
                if k in c:j[k]=path(k)
            if 'approvedDetail' in c:j['approvedDetail']=c['approvedDetail']
            job=base/f'job-{n}.json'
            t=c['badge']
            if isinstance(t,str):
                a,b=style(j,job)[1][t]
                t=dict(text=t,background=a,foreground=b)
            j['badge']=t
            row['stage']='compose'
            job.write_text(json.dumps(j,ensure_ascii=False,sort_keys=True),encoding='utf8')
            compose(job).save(base/j['still'])
            row['stage']='preflight'
            r=evaluate(job)
            (base/f'report-{n}.json').write_text(json.dumps(r))
            row.update(faces_found=len(r.get('detections',[])),verdict=r['status'],reason=';'.join(p['code'] for p in r['issues']))
            return 'RETRY' if r['status']=='BLOCK' else r['status']
        variants=spec.get('corrections',[])
        if len(variants)>3:raise ValueError('At most three ordered variants')
        first=attempt({},0)
        if first=='RETRY' and variants:
            def retry(step,n):
                if n>len(variants):return 'REVIEW'
                changes=variants[n-1]
                if set(changes)-{'plate','lines','layout','approvedDetail'}:raise ValueError('Unsupported correction field')
                outcome=attempt(changes,n)
                return 'REVIEW' if outcome=='RETRY' and n==len(variants)<3 else outcome
            state=run(work/'budget.sqlite',story,base,retry)
            if state['state']=='quarantined':row.update(verdict='QUARANTINED')
        if row['stage']=='preflight' and row['verdict'] in ('PASS','REVIEW') and auth:
            row['stage']='release'
            if not all(k in spec for k in ('generatorSession','risk','storyId','logo')): raise ValueError('Live metadata absent')
            evidence=auth/src.stem
            with tempfile.TemporaryDirectory() as d:
                record=release(base/f"job-{row['attempts']}.json",evidence/'receipt.json',
                              (evidence/'revision.txt').read_text().strip(),Path(d)/'checked.png',evidence/'authority.json')
                row.update(verdict=record['status'],reason=';'.join(p['code'] for p in record['issues']))
                if record['released'] and record.get('renderEligible'):
                    row['stage']='delivery'
                    video=evidence/'final.mp4'
                    if not video.exists():
                        video=Path(d)/'probe.mp4'
                        subprocess.run(['ffmpeg','-loglevel','error','-loop','1','-framerate','30','-i',record['cover'],
                            '-frames:v','33','-c:v','libx264','-threads','2','-preset','medium','-crf','18','-pix_fmt','yuv420p',str(video)],check=True,timeout=60)
                        row['stage']='delivery-probe'
                    result=verify(record,video)
                    row.update(verdict=result['status'],reason=str(result['issues'])[:400])
        elif row['verdict']=='PASS':row['verdict']='TECHNICAL_PASS'
    except Exception as e:row.update(verdict='ERROR',reason=str(e)[:400])
    row['peak_mib']=round(max(resource.getrusage(i).ru_maxrss for i in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN))/1024,2)
    return row

def batch(folder,output,auth=None,work=None):
    with tempfile.TemporaryDirectory() as d,open(output,'x',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,FIELDS)
        w.writeheader()
        folder=Path(folder).resolve()
        inputs=sorted(folder.glob('*.json'))
        if not inputs:raise ValueError('No JSON sidecars')
        for item in inputs:
            start=time.monotonic()
            cmd=[sys.executable,__file__,'--worker',str(item),str(work or d)]
            if auth:cmd+=['--authority-dir',str(auth)]
            try:
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=150,check=True)
                row=json.loads(p.stdout)
            except Exception as e: row=dict(item=item.stem,verdict='ERROR',stage='worker',reason=str(e))
            row['seconds']=round(time.monotonic()-start,3)
            for k,v in row.items():
                if isinstance(v,str) and v.startswith(('=','+','-','@')):row[k]="'"+v
            w.writerow(row)
            f.flush()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--authority-dir',type=Path)
    p.add_argument('--work',type=Path)
    p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.folder,a.output,a.authority_dir)))
    else:batch(a.folder,a.output,a.authority_dir,a.work)
