import unittest,tempfile,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageColor
import numpy as np
from preflight import ROOT,parse,sha,ink,evaluate,contrast
from compose import compose
from release import release

class Audit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d=Path(self.tmp.name)
        self.job=d/'test.json'
        self.receipt=d/'receipt.json'
        self.dest=d/'ok.png'
        self.sample=ROOT/'examples/solo.json'
        self.j=parse((ROOT/'examples/scene.json').read_bytes())
        self.j.update(layoutFile=str(ROOT/'arabic-reel-cover-layouts.json'),plate='art.png',logo='mark.png',still='out.png')
        art=Image.new('RGB',(1080,1920),'#101820')
        ImageDraw.Draw(art).ellipse((430,590,625,811),fill='#28a9f1')
        art.save(d/'art.png')
        logo=Image.new('RGBA',(112,64),'#203344')
        ImageDraw.Draw(logo).ellipse((35,10,77,52),fill='white')
        logo.save(d/'mark.png')
        self.j['approvedDetail'].update(reviewer='fixture editor',plateSha256=sha((d/'art.png').read_bytes()))
        self.save()
        compose(self.job).save(d/'out.png')
    def save(self): self.job.write_text(json.dumps(self.j))
    def approve(self,path=None):
        r=evaluate(path or self.job)
        self.assertEqual(r['status'],'PASS',r)
        self.receipt.write_text(json.dumps(dict(reviewer='fixture editor',revision='v2',decision='APPROVED',hashes=r['hashes'])))
    def run_gate(self): return release(self.job,self.receipt,'v2',self.dest)
    def test_happy(self):
        self.approve()
        self.assertTrue(self.run_gate()['released'])
        self.assertEqual(self.dest.read_bytes(),(self.job.parent/'out.png').read_bytes())
    def test_demo(self):
        self.approve(self.sample)
        self.assertEqual(release(self.sample,self.receipt,'v2',self.dest)['issues'][0]['code'],'DEMO_ASSET')
        self.assertFalse(self.dest.exists())
    def test_revision(self):
        self.approve()
        self.assertEqual(release(self.job,self.receipt,'v3',self.dest)['exitCode'],3)
        self.assertFalse(self.dest.exists())
    def test_stale(self):
        self.approve()
        self.j['note']='different'; self.save()
        self.assertEqual(self.run_gate()['exitCode'],3)
        self.assertFalse(self.dest.exists())
    def test_no_clobber(self):
        self.approve()
        self.dest.write_bytes(b'keep')
        with self.assertRaises(FileExistsError): self.run_gate()
        self.assertEqual(self.dest.read_bytes(),b'keep')
    def test_no_release_on_bad_preview(self):
        self.approve()
        self.j['lines'][0]='خبر مختلف'; self.save()
        self.assertEqual(self.run_gate()['exitCode'],1)
        self.assertFalse(self.dest.exists())
    def test_blank(self):
        p=self.job.parent/'art.png'
        Image.new('RGB',(1080,1920),'#101820').save(p)
        self.j['approvedDetail']['plateSha256']=sha(p.read_bytes()); self.save()
        compose(self.job).save(self.job.parent/'out.png')
        self.assertEqual(evaluate(self.job)['status'],'REVIEW')
    def test_badge(self):
        self.j['badge']['foreground']='#F59E0B'; self.save()
        self.assertEqual(evaluate(self.job)['issues'][0]['code'],'BADGE_POLICY')
    def test_palette(self):
        labels=parse((ROOT/'badges.json').read_bytes())
        self.assertEqual(len(labels),10)
        for name,colors in labels.items():
            w,h=ink(name,40).size
            self.assertTrue(w<=280 and h<=64)
            a,b=contrast(np.array([ImageColor.getrgb(c) for c in colors]))
            self.assertGreaterEqual(max(a,b)/min(a,b),4.5)
    def test_glyph(self):
        with self.assertRaises(ValueError): ink('خبر \U0001f6f8',112)
    def test_bidi(self):
        with self.assertRaises(ValueError): ink('إصدار \u2066GTA',112)
        self.assertLessEqual(ink('إصدار \u2066GTA 6\u2069',112).width,952)
    def test_duplicate(self):
        with self.assertRaises(ValueError): parse('{"a":1,"a":2}')
    def test_templates(self):
        cfg=parse((ROOT/'arabic-reel-cover-layouts.json').read_bytes())
        for k,n in [('solo',10),('duo',10),('scene',20)]:
            patterns=cfg['layouts'][k]['patterns']
            self.assertEqual(len(set(tuple(p) for p in patterns)),n)
            for p in patterns:
                self.assertEqual(len(p),2)
                self.assertTrue(all(t.strip() for t in p))
    def test_unfilled(self):
        self.j['lines'][0]='تأجيل {اللعبة}'; self.save()
        self.assertEqual(evaluate(self.job)['issues'][0]['code'],'UNFILLED_PATTERN')
    def test_recompose(self):
        for mode in ['solo','duo','scene']:
            path=ROOT/'examples'/f'{mode}.json'
            with Image.open(path.with_suffix('.png')) as expected:
                self.assertIsNone(ImageChops.difference(compose(path),expected).getbbox())
    def test_tiny_detail(self):
        self.j['approvedDetail']['box']=[540,705,1,1]; self.save()
        self.assertEqual(evaluate(self.job)['exitCode'],3)

if __name__=='__main__': unittest.main(verbosity=2)
