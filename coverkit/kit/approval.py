"""Compare an AI/owner decision against an independent, read-only newsroom record."""
import time,math
AI_CODES={'WORD_COUNT','EYE_POSITION','FACE_BALANCE','LOW_CONFIDENCE','FACE_COUNT','DETAIL_UNVERIFIED','UNEXPECTED_FACE'}
OWNER_CODES={'FLAT_ART','DETAIL_FLAT','DETAIL_TOO_SMALL'}
def nonempty(x): return isinstance(x,str) and bool(x.strip()) and x.strip()==x

def decide(j,r,receipt,live,receipt_hash,revision,config,now=None):
    """Return a hold reason or None. Never infer identity from the builder's job alone."""
    now=time.time() if now is None else now
    if r['status'] not in ('PASS','REVIEW'):return 'HARD_FAILURE'
    if not all(nonempty(live.get(k)) for k in ('storyId','revision','generatorSession','judgeSession',
            'copySession','copyEvent','buildEvent','viewEvent','judgePrincipal','risk')):
        return 'MISSING_ATTESTATION'
    if any(live[k]!=receipt.get(k) for k in ('storyId','revision','generatorSession','judgeSession',
            'copySession','copyEvent','buildEvent','viewEvent','judgePrincipal','risk')):
        return 'UNATTESTED_SESSION'
    if (live['storyId']!=j.get('storyId') or live['generatorSession']!=j.get('generatorSession')
        or live['revision']!=revision or live['risk']!=j.get('risk')): return 'WRONG_BUILD'
    if live['judgeSession'].casefold()==live['generatorSession'].casefold():return 'SELF_APPROVAL'
    if live['copySession'].casefold()==live['generatorSession'].casefold():return 'SELF_COPY_APPROVAL'
    if len({live['copyEvent'],live['buildEvent'],live['viewEvent']})!=3:return 'EVENT_REUSE'
    if live.get('receiptSha256')!=receipt_hash or live.get('active') is not True:return 'UNTRUSTED_RECEIPT'
    times=[live.get(k) for k in ('copyAt','builtAt','viewedAt','expiresAt')]
    if not all(type(v) in (int,float) and math.isfinite(v) for v in times) or not (0<times[0]<times[1]<times[2]<=now<times[3]):
        return 'EXPIRED_OR_OUT_OF_ORDER'
    if live.get('copyApproved') is not True or live.get('viewApproved') is not True:return 'MISSING_STAGE'
    if (receipt.get('decision')!='APPROVED' or receipt.get('hashes')!=r['hashes']
        or receipt.get('reviewer')!=live['judgePrincipal'] or receipt.get('kind')!='independent-ai'
        or receipt.get('viewedStill')!=r['hashes']['still']):return 'WRONG_RECEIPT'
    codes={p['code'] for p in r['issues']}
    if any(p['level']!='REVIEW' for p in r['issues']):return 'HARD_FAILURE'
    if codes-(AI_CODES|OWNER_CODES):return 'UNKNOWN_REASON'
    cleared=receipt.get('cleared')
    if not isinstance(cleared,dict) or set(cleared)!=codes or not all(map(nonempty,cleared.values())):return 'UNRESOLVED_REVIEW'
    if 'DETAIL_UNVERIFIED' in codes and 'approvedDetail' in j:return 'STALE_DETAIL'
    if codes & {'FACE_COUNT','DETAIL_UNVERIFIED','UNEXPECTED_FACE'}:
        mode=j['layout']
        layout=config['layouts'][mode]
        zones=[layout['detailContain']] if mode=='scene' else layout['faceContain']
        boxes=receipt.get('subjectBoxes',[])
        if not isinstance(boxes,list) or len(boxes)!=len(zones):return 'SUBJECT_EVIDENCE'
        for b,(u,v,s,t) in zip(boxes,zones):
            if not isinstance(b,list) or len(b)!=4 or any(type(i)!=int for i in b):return 'SUBJECT_EVIDENCE'
            x,y,w,h=b
            if not (min(w,h)>=32 and x>=u and y>=v and x+w<=u+s and y+h<=v+t):return 'SUBJECT_EVIDENCE'
    risk=live['risk']
    if risk not in ('routine','risky','exceptional'):return 'UNKNOWN_RISK'
    if risk=='exceptional':return 'EXCEPTIONAL_HOLD'
    if risk=='risky':
        ping=live.get('ownerNotifiedAt')
        if type(ping) not in (int,float) or not 0<ping<=now-1800:return 'WAIT_30_MIN'
        if ping<times[2] and (live.get('ownerDecision') is not None or live.get('sameIncident') is not True):
            return 'STALE_NOTIFICATION'
    if live.get('ownerDecision') not in (None,'APPROVED'):return 'OWNER_HOLD'
    if risk=='risky' and live.get('ownerDecision') is None and not (codes & OWNER_CODES):
        if (live.get('timeoutRoute')!='report' or live.get('notificationDelivered') is not True
            or type(live.get('inboxCheckedAt')) not in (int,float)
            or not max(times[2],ping+1800,now-60)<=live['inboxCheckedAt']<=now
            or live.get('inboxStatus')!='NO_REPLY' or j.get('badge',{}).get('text')!='تقرير'
            or live.get('reportCopyApproved') is not True):
            return 'REPORT_REAPPROVAL_REQUIRED'
        return None
    if risk=='risky' or codes & OWNER_CODES:
        ts=live.get('ownerAt')
        if (live.get('ownerDecision')!='APPROVED' or not nonempty(live.get('ownerEvent'))
            or type(ts) not in (int,float) or not (live['ownerNotifiedAt'] if risk=='risky' else times[2])<=ts<=now):
            return 'OWNER_REQUIRED'
    return None
