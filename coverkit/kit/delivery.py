"""Verify Buffer's thumbnail and complete hold on the final video, before scheduling."""
import json,subprocess,sys,argparse,hashlib
from pathlib import Path
import numpy as np
from PIL import Image

def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def released(record):
    if record.get('released') is not True or record.get('renderEligible') is not True or record.get('status')!='PASS' or record.get('exitCode')!=0:
        raise ValueError('Cover has not been released')
    if not record.get('revision') or digest(record['cover'])!=record['hashes']['still']:
        raise ValueError('Released file or revision missing/changed')
    return record['cover']

REGIONS={'whole':(0,0,1080,1920),'logo':(64,480,176,544),'badge':(736,480,1016,544),
         'subjects':(64,556,1016,1032),'line1':(64,1080,1016,1244),'line2':(64,1256,1016,1420)}

def verify(record,mp4,offset=0):
    cover=released(record)
    result=dict(status='BLOCK',exitCode=1,offsetMs=offset,holdMs=1000,revision=record['revision'],
                coverSha256=record['hashes']['still'],mp4Sha256=digest(mp4),issues=[])
    def block(reason):
        result['issues'].append(reason)
        return result
    if type(offset)!=int or offset!=0:return block('OFFSET')
    args=['ffprobe','-v','error','-select_streams','v:0','-show_format','-show_streams','-show_frames',
          '-read_intervals','%+#45','-show_entries','format=format_name:stream=codec_name,width,height,avg_frame_rate:frame=best_effort_timestamp_time',
          '-of','json',str(mp4)]
    probe=json.loads(subprocess.check_output(args,timeout=25))
    stream=probe['streams'][0]
    if ('mp4' not in probe['format']['format_name'].split(',') or stream['codec_name']!='h264'
        or (stream['width'],stream['height'])!=(1080,1920) or stream['avg_frame_rate']!='30/1'):
        return block('FORMAT')
    pts=[float(f['best_effort_timestamp_time']) for f in probe['frames'][:31]]
    if len(pts)!=31 or not all(abs(p-i/30)<.0001 for i,p in enumerate(pts)):return block('TIMESTAMPS')
    idx=0
    result.update(thumbnailFrame=idx,thumbnailTime=pts[idx])
    ref=np.array(Image.open(cover).convert('RGB'))
    if ref.shape!=(1920,1080,3):return block('COVER_SIZE')
    # Decode in presentation order. No fast seeking to a nearby keyframe.
    data=subprocess.check_output(['ffmpeg','-v','error','-threads','2','-i',str(mp4),'-map','0:v:0','-frames:v','30',
        '-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],timeout=40)
    if len(data)!=30*ref.size:return block('SHORT_DECODE')
    worst={key:[0.,0.] for key in REGIONS}
    for i,f in enumerate(np.frombuffer(data,np.uint8).reshape(30,*ref.shape)):
        delta=np.abs(f.astype(np.int16)-ref)
        metrics={}
        for key,(x,y,r,b) in REGIONS.items():
            part=delta[y:b,x:r]
            mae=float(part.mean())
            frac=float((part.sum(axis=2)>120).mean())
            if mae>(6 if key=='whole' else 10) or frac>(.015 if key=='whole' else .04):
                result['issues'].append(dict(frame=i,region=key,mae=mae,highFraction=frac))
            metrics[key]=[round(mae,4),round(frac,6)]
            worst[key]=[max(a,b) for a,b in zip(worst[key],metrics[key])]
        if i==idx:result['offsetMetrics']=metrics
    result['worstMetrics']=worst
    if digest(mp4)!=result['mp4Sha256'] or digest(cover)!=result['coverSha256']:return block('CHANGED')
    if not result['issues']:result.update(status='PASS',exitCode=0)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('release')
    p.add_argument('mp4')
    p.add_argument('--offset',type=int,default=0)
    args=p.parse_args()
    try:r=verify(json.loads(Path(args.release).read_bytes()),args.mp4,args.offset)
    except Exception as e:r=dict(status='ERROR',exitCode=2,error=str(e))
    print(json.dumps(r))
    sys.exit(r['exitCode'])
