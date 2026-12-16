"""Re-run both checks and write a new, verified cover only for an independently approved job."""
import argparse,json,sys
from pathlib import Path
from preflight import evaluate,parse,sha,ROOT

from approval import decide

def release(job,receipt,revision,dest,authority=None):
    job,receipt,dest=map(Path,(job,receipt,dest))
    r=evaluate(job)
    r.update(released=False,renderEligible=False)
    if r['status'] not in ('PASS','REVIEW'): return r
    j=parse(job.read_bytes())
    receipt_bytes=receipt.read_bytes()
    trust=parse(receipt_bytes)
    def hold(code):
        r.update(status='REVIEW',exitCode=3)
        r['issues'].append(dict(level='REVIEW',code=code,detail='Do not render'))
        return r
    if authority is not None:
        live=parse(Path(authority).read_bytes())
        cfg=(job.parent/j['layoutFile']).read_bytes()
        if sha(cfg)!=r['hashes']['layoutFile']:return hold('STALE_LAYOUT')
        reason=decide(j,r,trust,live,sha(receipt_bytes),revision,parse(cfg))
        if reason:return hold(reason)
        r['cleared']=trust['cleared']
        r['viewEvent']=live['viewEvent']
        r.update(storyId=live['storyId'],generatorSession=live['generatorSession'])
        r['receiptSha256']=sha(receipt_bytes)
    elif any(k in j for k in ('storyId','risk','generatorSession')) or any(k in trust for k in ('kind','judgeSession','generatorSession')):
        return hold('AUTHORITY_REQUIRED')
    elif r['status']!='PASS':return r
    if any(r['hashes'][k] in EXAMPLES for k in ('plate','still','logo')):
        return hold('DEMO_ASSET')
    if j.get('approvedDetail',{}).get('reviewer','').lower().startswith('sample'):
        return hold('DEMO_APPROVAL')
    if not (trust.get('decision')=='APPROVED' and isinstance(trust.get('reviewer'),str)
            and trust['reviewer'].strip() and isinstance(revision,str) and revision.strip()
            and trust.get('revision')==revision and trust.get('hashes')==r['hashes']):
        return hold('UNAPPROVED_OR_STALE')
    data=(job.parent/j['still']).read_bytes()
    if sha(data)!=r['hashes']['still'] or sha(job.read_bytes())!=r['hashes']['job']:
        return hold('CHANGED_DURING_CHECK')
    with dest.open('xb') as f: f.write(data)
    r.update(released=True,renderEligible=authority is not None,status='PASS',exitCode=0,revision=revision,cover=str(dest.resolve()),reviewer=trust['reviewer'])
    return r

EXAMPLES=set(parse((ROOT/'demo-hashes.json').read_bytes()).values())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ['job','receipt','revision','dest']: p.add_argument(arg)
    p.add_argument('--authority',required=True,help='Trusted scheduler record, never a job field')
    a=p.parse_args()
    try: r=release(a.job,a.receipt,a.revision,a.dest,a.authority)
    except Exception as e: r=dict(status='ERROR',exitCode=2,released=False,error=str(e))
    print(json.dumps(r,ensure_ascii=False))
    sys.exit(r['exitCode'])
