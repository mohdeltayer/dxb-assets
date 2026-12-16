import csv,json,tempfile,time,subprocess,sys,unittest
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from preflight import ROOT,parse,sha,evaluate
from fit import Type,style,validate_table
from art import salient,logo_canvas
from compose import compose
from corrections import run,recover,STEPS
from release import release
from delivery import verify
from shadow import batch
from approval import decide

def write(path,x):path.write_text(json.dumps(x),encoding='utf8')

def records(j,report,now,cleared=None):
    # Synthetic records ONLY for isolated tests. Production must query an independent ledger.
    common=dict(storyId=j['storyId'],revision='v2',risk=j['risk'],generatorSession=j['generatorSession'],
        judgeSession='J',judgePrincipal='desk2',copySession='C',copyEvent='evt1',buildEvent='evt2',viewEvent='evt3')
    receipt=dict(**common,kind='independent-ai',reviewer='desk2',decision='APPROVED',
                 viewedStill=report['hashes']['still'],hashes=report['hashes'],cleared=cleared or {})
    live=dict(**common,copyAt=now-4000,builtAt=now-3900,viewedAt=now-3800,expiresAt=now+600,
        active=True,copyApproved=True,viewApproved=True,receiptSha256=sha(json.dumps(receipt).encode()))
    return receipt,live

class Kit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=d=Path(tmp.name)
        self.j=dict(layout='solo',storyId='id',generatorSession='G',risk='routine',layoutFile=str(ROOT/'arabic-reel-cover-layouts.json'),
            lines=['بطلة جديدة','تنضم إلى الفريق'],fontPx=112,plate='art.png',still='out.png',logo='mark.png',
            badge=dict(text='رسمي',background='#5552E0',foreground='#F4F3FF'))
        self.path=d/'item.json'
        self.db=d/'state.sqlite'
        self.now=10000
        self.r=dict(status='PASS',hashes=dict(still='hash'),issues=[])
        self.cfg=parse((ROOT/'arabic-reel-cover-layouts.json').read_bytes())
    def fixture(self):
        img=Image.new('RGB',(1080,1920),'#141332')
        ImageDraw.Draw(img).rectangle((450,608,640,790),fill='#28B6F6')
        img.save(self.d/'art.png')
        mark=Image.new('RGBA',(96,96))
        ImageDraw.Draw(mark).ellipse((1,1,94,94),'white')
        mark.save(self.d/'mark.png')
        write(self.path,self.j)
        compose(self.path).save(self.d/'out.png')
        return evaluate(self.path)
    def decision(self,live=None,receipt=None,clear=None):
        t,l=records(self.j,self.r,self.now,clear)
        t.update(receipt or {})
        l.update(live or {})
        return decide(self.j,self.r,t,l,sha(json.dumps(t).encode()),'v2',self.cfg,self.now)
    def test_hooks(self):
        t=Type()
        for pair in [['حفل The Game Awards','يسجّل 5.77 مليون مشاهد'],['ستصل Terraria إلى','لعبة Vampire Survivors'],['سيعتمد ريميك KOTOR','على القتال المباشر']]:
            r=t.fit(pair)
            self.assertIsNone(r['fitSize'])
            self.assertEqual(r['measuredAt'],96)
            for m in r['lines']:self.assertEqual(m['overflowX'],max(m['width']-952,0))
    def test_ladder(self):
        t=Type()
        self.assertEqual(t.fit(self.j['lines'])['fitSize'],112)
        self.assertEqual(t.fit(['Vampire Survivors','تحديث جديد'])['fitSize'],100)
        with self.assertRaises(ValueError):t.fit(['أ','ب','ج'])
    def test_static_supplied(self):
        # Separate, non-variable static instance generated in a temporary folder only.
        out=self.d/'static.ttf'
        with TTFont(ROOT/'Arabic.ttf') as f:instantiateVariableFont(f,{'wght':700,'wdth':70},inplace=True).save(out)
        self.j['fontPath']=str(out)
        self.assertNotEqual(Type(out).fit(self.j['lines'])['lines'],Type().fit(self.j['lines'])['lines'])
        r=self.fixture()
        self.assertEqual(r['status'],'PASS',r)
        self.assertEqual(r['hashes']['activeFont'],sha(out.read_bytes()))
        del self.j['fontPath']
        write(self.path,self.j)
        self.assertEqual(evaluate(self.path)['status'],'BLOCK')
    def test_custom_table(self):
        table={'رسمي':['#5552E0','#F4F3FF']}
        write(self.d/'desk.json',table)
        self.j['badgeTable']='desk.json'
        self.assertEqual(self.fixture()['status'],'PASS')
    def test_brand(self):
        f=Type()
        rows=validate_table(parse((ROOT/'channel-badges.json').read_bytes()),f)
        self.assertEqual(len(rows),16)
        self.assertTrue(all(r['size'][0]<=280 and r['size'][1]<=64 and r['contrast']>=4.5 for r in rows.values()))
        for v in [{'تقرير':['#FF00FF','black']},{'حوار':['white','white']},{'عنوان كبير جدا جدا جدا جدا':['black','white']}]:
            with self.assertRaises(ValueError):validate_table(v,f)
    def test_square(self):
        self.assertEqual(logo_canvas(Image.new('RGBA',(128,128),'black')).getbbox(),(0,0,64,64))
    def test_shades(self):
        for m in ('minimum','local'):
            r=evaluate(ROOT/'examples'/(m+'.json'))
            self.assertEqual(r['status'],'PASS')
            self.assertGreater(r['shading']['opacityPercent'],0)
            self.assertTrue(all(t['contrastP05']>=4.5 for t in r['lines']))
        with Image.open(ROOT/'examples/local.png') as a,Image.open(ROOT/'examples/daylight.png') as b:
            self.assertIsNone(ImageChops.difference(a.crop((0,1500,1080,1920)),b.crop((0,1500,1080,1920))).getbbox())
    def test_no_face(self):
        r=self.fixture()
        self.assertEqual(r['detections'],[])
        self.assertTrue(r['saliency']['accepted'])
        self.assertEqual(r['status'],'PASS')
    def test_ambiguous(self):
        a=Image.new('RGB',(1080,1920),'black')
        targets=[[240,556,600,300]]
        self.assertFalse(salient(a,targets)['accepted'])
        for x in (270,640):ImageDraw.Draw(a).rectangle((x,620,x+120,760),'white')
        self.assertFalse(salient(a,targets)['accepted'])
    def test_self(self):
        self.assertEqual(self.decision({'judgeSession':'G'},{'judgeSession':'G'}),'SELF_APPROVAL')
        self.assertTrue(self.decision({'judgeSession':'fake'}))
        self.assertEqual(self.decision({'copySession':'G'},{'copySession':'G'}),'SELF_COPY_APPROVAL')
    def test_attestation(self):
        for k,v in [('active',False),('copyApproved',False),('viewApproved',False),('expiresAt',self.now),('builtAt',0),('receiptSha256','x')]:
            self.assertTrue(self.decision({k:v}))
    def test_risky(self):
        self.j['risk']='risky'
        owner=dict(ownerEvent='ok',ownerDecision='APPROVED',ownerAt=self.now-10,ownerNotifiedAt=self.now-1800)
        self.assertEqual(self.decision(owner|dict(ownerNotifiedAt=self.now-1799)),'WAIT_30_MIN')
        self.assertTrue(self.decision(dict(ownerNotifiedAt=self.now-1801)))
        self.assertIsNone(self.decision(owner))
    def test_exception(self):
        self.j['risk']='exceptional'
        self.assertEqual(self.decision(),'EXCEPTIONAL_HOLD')
    def test_ai_clear(self):
        self.r.update(status='REVIEW',issues=[dict(level='REVIEW',code='WORD_COUNT')])
        self.assertTrue(self.decision())
        self.assertIsNone(self.decision(clear={'WORD_COUNT':'Verified line breaks'}))
        self.r['status']='BLOCK'
        self.assertEqual(self.decision(clear={'WORD_COUNT':'ok'}),'HARD_FAILURE')
    def test_ai_box(self):
        self.r.update(status='REVIEW',issues=[dict(level='REVIEW',code='FACE_COUNT')])
        self.assertEqual(self.decision(clear={'FACE_COUNT':'checked'}),'SUBJECT_EVIDENCE')
        self.assertTrue(self.decision(receipt={'subjectBoxes':[[0,0,100,120]]},clear={'FACE_COUNT':'checked'}))
    def test_owner(self):
        self.r.update(status='REVIEW',issues=[dict(level='REVIEW',code='FLAT_ART')])
        self.assertEqual(self.decision(clear={'FLAT_ART':'stylistic'}),'OWNER_REQUIRED')
        self.assertIsNone(self.decision(dict(ownerAt=self.now-1,ownerDecision='APPROVED',ownerEvent='owner'),clear={'FLAT_ART':'stylistic'}))
    def test_release(self):
        r=self.fixture()
        rec,live=records(self.j,r,time.time())
        write(self.d/'receipt',rec);write(self.d/'live',live)
        args=self.path,self.d/'receipt','v2',self.d/'dest'
        self.assertFalse(release(*args)['released'])
        self.assertTrue(release(*args,self.d/'live')['released'])
    def test_manual_not_renderable(self):
        from delivery import released
        with self.assertRaises(ValueError):
            released(dict(released=True,status='PASS',exitCode=0,renderEligible=False))
    def test_ai_clear_release(self):
        self.j['lines']=['بطل','جديد']
        r=self.fixture()
        self.assertEqual(r['status'],'REVIEW')
        rec,live=records(self.j,r,time.time(),{'WORD_COUNT':'Two readable words match the verified story'})
        write(self.d/'receipt',rec);write(self.d/'live',live)
        args=self.path,self.d/'receipt','v2',self.d/'dest',self.d/'live'
        self.assertTrue(release(*args)['renderEligible'])
    def test_restart(self):
        script="from corrections import run;import sys,os;run(sys.argv[1],'id',sys.argv[2],lambda *args: os._exit(9))"
        self.assertEqual(subprocess.run([sys.executable,'-c',script,str(self.db),str(self.d/'job')],cwd=ROOT).returncode,9)
        self.assertTrue(recover(self.db,'id',1))
        called=[]
        result=run(self.db,'id',self.d/'new',lambda s,n: called.append(n) or 'RETRY')
        self.assertEqual(called,[2,3]);self.assertEqual(result['state'],'quarantined')
    def test_exhaust(self):
        called=[]
        for _ in range(2):run(self.db,'id',self.d/'job',lambda s,n:called.append(s) or 'RETRY')
        self.assertEqual(called,list(STEPS))
        self.assertEqual(run(self.db,'other',self.d/'job',lambda s,n:'PASS')['attempts'],1)
        with self.assertRaises(ValueError):run(self.db,'a',self.d,lambda s,n:'PASS')
    def test_delivery(self):
        r=self.fixture()
        rec,live=records(self.j,r,time.time())
        write(self.d/'receipt',rec);write(self.d/'live',live)
        record=release(self.path,self.d/'receipt','v2',self.d/'dest.png',self.d/'live')
        self.assertTrue(record['released'])
        path=self.d/'final.mp4'
        for vf,ok in [('null',True),('drawbox=x=736:y=480:w=280:h=64:color=white:t=fill',False),
                      ("drawbox=x=0:y=0:w=1080:h=1920:color=red:t=fill:enable='eq(n,29)'",False)]:
            subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-framerate','30','-i',record['cover'],'-vf',vf,
                            '-frames:v','33','-c:v','libx264','-threads','2','-pix_fmt','yuv420p',str(path)],check=True)
            result=verify(record,path)
            self.assertEqual(result['thumbnailFrame'],0)
            self.assertEqual(result['status']=='PASS',ok,result)
        self.assertEqual(verify(record,path,400)['status'],'BLOCK')
    def test_shadow(self):
        self.fixture()
        (self.d/'bad.json').write_text('invalid')
        output=self.d/'results.csv'
        batch(self.d,output)
        with output.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
        self.assertEqual([x['verdict'] for x in rows],['ERROR','TECHNICAL_PASS'])
        self.assertTrue(float(rows[1]['peak_mib'])>0)
    def test_full_replay(self):
        self.fixture()
        work=self.d/'scratch'
        batch(self.d,self.d/'first.csv',work=work)
        r=parse((work/'item/report-0.json').read_bytes())
        receipt,live=records(self.j,r,time.time())
        d=self.d/'auth/item';d.mkdir(parents=True)
        write(d/'receipt.json',receipt);write(d/'authority.json',live)
        (d/'revision.txt').write_text('v2')
        batch(self.d,self.d/'second.csv',d.parent,work)
        with (self.d/'second.csv').open(encoding='utf-8-sig') as f:row=next(csv.DictReader(f))
        self.assertEqual(row['verdict'],'PASS',row)
        self.assertEqual(row['stage'],'delivery-probe')

if __name__=='__main__':unittest.main(verbosity=2)
