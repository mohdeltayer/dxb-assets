"""Mechanics probe only (step 7): the hold replaces frames 0-29 of a real published MP4, then kit delivery.verify
checks timestamps, all 30 held frames and the offset. The record is a PROBE built here: it is not a release, it is
never render-eligible and nothing is sent anywhere."""
import sys, json, hashlib, subprocess
from pathlib import Path
sys.path.insert(0, sys.argv[1] + '/coverkit/kit'); sys.path.insert(0, sys.argv[1] + '/coverkit/integration')
import deliver_real as D
from delivery import verify
import gate as G
for name in sys.argv[2:]:
    w = Path(f'dv/w-{name}'); src = f'dv/{name}.mp4'
    cover = w / 'cover.png'; final = w / 'probe-final.mp4'
    D.hold(src, cover, final)
    h = hashlib.sha256(cover.read_bytes()).hexdigest()
    rec = {'released': True, 'renderEligible': True, 'status': 'PASS', 'exitCode': 0, 'revision': 'probe', 'cover': str(cover), 'hashes': {'still': h}}
    r = verify(rec, final, 0)
    bad = verify(rec, final, 400)
    pr = lambda p: subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,avg_frame_rate,profile','-of','json',p]).decode()
    a, b = json.loads(pr(src)), json.loads(pr(str(final)))
    ig = G.buffer_payload('instagram','mock','t')
    print(json.dumps({'reel': name, 'delivery': r['status'], 'issues': r['issues'][:2], 'worst_whole': r.get('worstMetrics', {}).get('whole'),
        'thumb_frame_time': r.get('thumbnailTime'), 'offset400': bad['status'] + ':' + str(bad['issues'][:1]),
        'dur_in': a['format']['duration'], 'dur_out': b['format']['duration'],
        'fps_in': a['streams'][0]['avg_frame_rate'], 'fps_out': b['streams'][0]['avg_frame_rate'],
        'ig_offset': ig['assets'][0]['video']['metadata']['thumbnailOffset'],
        'x_has_offset': 'thumbnailOffset' in json.dumps(G.buffer_payload('x','m','t'))}))
