import unittest,tempfile,sqlite3
from pathlib import Path
from newsroom import Ledger,BEFORE,AFTER
from test_v12 import records
from approval import decide
from delivery import digest
from preflight import select_faces
from fit import copy_errors

class Test(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p=Path(d.name)
        self.db=Ledger(p/'events.db')
        f=p/'cover';f.write_bytes(b'fixture')
        self.h=digest(f)
        self.rel=dict(released=True,renderEligible=True,status='PASS',exitCode=0,revision='v2',storyId='s',
                      generatorSession='G',cover=str(f),hashes=dict(still=self.h))
        self.flags=dict(bootId='w',configHash='config',readOK=True,generatorSession='G',effective=dict.fromkeys(BEFORE+AFTER,True))
        self.video=dict(status='PASS',exitCode=0,revision='v2',mp4Sha256='video',coverSha256=self.h,offsetMs=0,holdMs=1000)
        for s in BEFORE:self.db.event('s','v2',s,'PASS','J',still=self.h)
    def start(self,why=''):return self.db.reserve_render('s','v2',self.flags,self.rel,why)
    def finish(self):
        self.start()
        for s in AFTER:self.db.event('s','v2',s,'PASS','J',mp4='video')
    def claim(self):return self.db.claim('s','v2',self.flags,'instagram','desk',self.video)
    def test_switch(self):
        self.flags['effective']['headline_fit']=False
        self.assertRaises(ValueError,self.start)
    def test_session(self):
        self.finish()
        self.db.event('s','v2','final_view','PASS','g',mp4='video')
        self.assertRaises(ValueError,self.claim)
    def test_duplicate(self):
        self.finish()
        self.assertEqual(self.claim(),{'thumbnailOffset':0})
        self.db=Ledger(self.db.path)
        self.assertRaises(sqlite3.IntegrityError,self.claim)
        self.db.submitted('s','instagram','desk','remote1')
        self.assertEqual(self.db.story('s')['submissions'][0]['external_id'],'remote1')
        self.assertEqual(self.db.claim('s','v2',self.flags,'x','desk',self.video),{})
    def test_reason(self):
        self.finish()
        self.assertRaises(ValueError,self.start)
        self.assertEqual(self.start('bad audio'),1)
        self.assertRaises(ValueError,self.claim)
        self.assertEqual(self.db.story('s')['events'][-1]['reason'],'bad audio')
    def test_stale(self):
        self.finish()
        self.video['mp4Sha256']='new'
        self.assertRaises(ValueError,self.claim)
    def test_release(self):
        self.rel['renderEligible']=False
        self.assertRaises(ValueError,self.start)
    def test_face(self):
        a,b=select_faces([dict(score=s,box=[0,0,w,w]) for s,w in [(.79,400),(.80,64),(.98,45)]])
        self.assertEqual([f['score'] for f in a],[.80])
        self.assertEqual(len(b),2)
    def test_arabic(self):
        for t in ['Xbox','١٢ لعبة','(لعبة)','هل تصدر','12','؟']:
            self.assertTrue(copy_errors([t,'تصدر اليوم']))
        self.assertFalse(copy_errors(['تدعم Xbox','اللغة العربية']))
    def timeout(self,label='تقرير',**kw):
        j=dict(storyId='s',generatorSession='G',risk='risky',badge=dict(text=label))
        r=dict(status='PASS',issues=[],hashes=dict(still=self.h))
        receipt,live=records(j,r,10000)
        live.update(ownerNotifiedAt=8200,notificationDelivered=True,inboxStatus='NO_REPLY',inboxCheckedAt=10000,
                    timeoutRoute='report',reportCopyApproved=True)
        live.update(kw)
        return decide(j,r,receipt,live,live['receiptSha256'],'v2',{},10000)
    def test_timeout(self):
        self.assertIsNone(self.timeout())
        self.assertTrue(self.timeout('رسمي'))
        self.assertTrue(self.timeout(ownerNotifiedAt=8201))
        self.assertTrue(self.timeout(ownerDecision='REJECTED'))
        self.assertTrue(self.timeout(inboxCheckedAt=9999))
        self.assertTrue(self.timeout(notificationDelivered=False))
    def test_reapproval(self):
        self.assertTrue(self.timeout(viewedAt=9999))
        self.assertIsNone(self.timeout(viewedAt=9999,sameIncident=True))

if __name__=='__main__':unittest.main()
