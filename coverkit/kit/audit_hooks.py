"""Read the newsroom CSVs; never fetch stories. Re-measure, do not rewrite facts."""
import csv,collections,json,sys,unicodedata
from pathlib import Path
from fit import Type,copy_errors

def main(source,faces,output,font):
    f=Type(font) if font else Type()
    rows=list(csv.DictReader(Path(source).open(encoding='utf-8-sig')))
    checks=list(csv.DictReader(Path(faces).open(encoding='utf-8-sig')))
    out=[]
    for idx,row in enumerate(rows,1):
        lines=row['hook'].split(' / ')
        if len(lines)!=int(row['lines']):raise ValueError(idx)
        widths=[f.ink(t,96).width for t in lines]
        measured=f.fit(lines)['fitSize'] if len(lines)==2 else None
        why=copy_errors(lines)
        if len(lines)!=2: why.append('SPLIT')
        elif not measured:why.append('OVERFLOW')
        words=' '.join(lines).split()
        choices=[]
        if why:
            for k in range(1,len(words)):
                pair=[' '.join(words[:k]),' '.join(words[k:])]
                if copy_errors(pair):continue
                if words[k-1].isdigit():continue
                res=f.fit(pair)
                if res['fitSize']:choices.append((res['fitSize'],' / '.join(pair)))
        px,pair=max(choices,default=('', ''))
        out.append(dict(row=idx,story=row['story'],hook=row['hook'],chip=row['chip'],v11=row['largest_fit_px_0_none'],
            line1_96=widths[0],line2_96=widths[1] if len(widths)>1 else '',widest96=max(widths),
            fit_size=measured or '',copy_or_size_failure=';'.join(why),triage='REVIEW_BREAK' if pair else 'REWRITE' if why else 'FITS',
            possible_break_not_approved=pair,break_px=px))
    with open(output,'x',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,list(out[0]))
        writer.writeheader();writer.writerows(out)
    c=collections.Counter
    print(json.dumps(dict(font=f.digest,hooks=len(out),unique_hooks=len(set(r['story'] for r in out)),
         rawFits=c(r['fit_size'] or 'none' for r in out),triage=c(r['triage'] for r in out),
         chips=c(r['chip'] for r in out),openings=sum('ARABIC_FIRST' in r['copy_or_size_failure'] for r in out),
         faces=len(checks),unique_covers=len(set(r['story'] for r in checks)),
         coverGroups=c('strong' if int(r['faces_ge_0.80']) else 'weakOnly' if int(r['faces']) else 'none' for r in checks),
         mixed=sum(int(r['faces'])>int(r['faces_ge_0.80'])>0 for r in checks),
         twoStrong=sum(int(r['faces_ge_0.80'])>=2 for r in checks)),ensure_ascii=False,indent=2))

if __name__=='__main__': main(*sys.argv[1:4],sys.argv[4] if len(sys.argv)>4 else None)
