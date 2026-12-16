"""Trusted worker adapter. Store the DB outside jobs. No Buffer calls here."""
import sqlite3,json,time,contextlib
from pathlib import Path

BEFORE=('intake','commission','write','headline_fit','copy_fact','assets','text_fit',
        'duplicate','date','sound','capture','layout','compose','preflight','cover_view','cover_release')
AFTER=('render','final_file','encoded_cover','final_view')
class Ledger:
    def __init__(self,path):
        self.path=Path(path)
        with self.db() as db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS events(
                id INTEGER PRIMARY KEY,story TEXT,rev TEXT,station TEXT,verdict TEXT,
                actor TEXT,attempt INTEGER,reason TEXT,details TEXT,at REAL);
              CREATE INDEX IF NOT EXISTS timeline ON events(story,rev,id);
              CREATE TABLE IF NOT EXISTS claims(
                story TEXT,platform TEXT,account TEXT,rev TEXT,mp4 TEXT,state TEXT,
                external_id TEXT, PRIMARY KEY(story,platform,account));
            """)
    @contextlib.contextmanager
    def db(self):
        with contextlib.closing(sqlite3.connect(self.path,timeout=15,isolation_level=None)) as db:
            db.row_factory=sqlite3.Row
            db.execute('PRAGMA synchronous=FULL')
            db.execute('BEGIN IMMEDIATE')
            try:yield db
            except BaseException:db.rollback();raise
            else:db.commit()
    def event(self,story,rev,station,verdict,actor,attempt=0,reason='',**details):
        if not all(isinstance(v,str) and v.strip() for v in (story,rev,station,verdict,actor)):
            raise ValueError('missing event identity')
        if type(attempt)!=int or attempt<0:raise ValueError('invalid attempt')
        if (attempt or verdict!='PASS') and not reason.strip():raise ValueError('reason required')
        if station=='render_start':raise ValueError('use reserve_render')
        with self.db() as db:
            db.execute('INSERT INTO events VALUES(NULL,?,?,?,?,?,?,?,?,?)',
                    (story,rev,station,verdict,actor,attempt,reason,json.dumps(details),time.time()))
    def story(self,story):
        with self.db() as db:
            events=[dict(r) for r in db.execute('SELECT * FROM events WHERE story=? ORDER BY id',(story,))]
            for r in events:r['details']=json.loads(r['details'])
            return dict(story=story,events=events,submissions=[dict(r) for r in db.execute('SELECT * FROM claims WHERE story=?',(story,))])
    def _check(self,db,story,rev,stations,flags):
        # Effective state must be reported by this worker, not the desired values in a UI.
        if not flags.get('bootId') or not flags.get('configHash') or flags.get('readOK') is not True:
            raise ValueError('no live feature-switch readback')
        rows=list(db.execute('SELECT * FROM events WHERE story=? AND rev=? ORDER BY id',(story,rev)))
        latest={r['station']:r for r in rows}
        for s in stations:
            if flags.get('effective',{}).get(s) is not True or s not in latest or latest[s]['verdict']!='PASS':
                raise ValueError('disabled, missing or failed station: '+s)
        if not flags.get('generatorSession'):raise ValueError('unknown builder')
        for s in ('copy_fact','cover_view','final_view'):
            if s in stations and latest[s]['actor'].strip().casefold()==flags['generatorSession'].strip().casefold():
                raise ValueError('builder cannot review: '+s)
        return latest
    def reserve_render(self,story,rev,flags,release,reason=''):
        from delivery import released
        released(release)
        with self.db() as db:
            rows=self._check(db,story,rev,BEFORE,flags)
            if release.get('revision')!=rev or release.get('storyId')!=story or release.get('generatorSession')!=flags['generatorSession']:
                raise ValueError('wrong story or revision')
            if json.loads(rows['cover_release']['details']).get('still')!=release['hashes']['still']:
                raise ValueError('unbound cover')
            if 'render_start' in rows and ('render' not in rows or rows['render']['id']<rows['render_start']['id']):
                raise ValueError('render already in flight')
            n=db.execute("SELECT count(*) FROM events WHERE story=? AND station='render_start'",(story,)).fetchone()[0]
            if n and not reason.strip():raise ValueError('re-render needs a reason')
            db.execute("INSERT INTO events VALUES(NULL,?,?,'render_start','START',?,?,?,?,?)",
                (story,rev,flags['generatorSession'],n,reason or 'first render',json.dumps(flags),time.time()))
            return n
    def claim(self,story,rev,flags,platform,account,delivery):
        if not account.strip() or platform not in ('instagram','x','threads'):raise ValueError('invalid destination')
        with self.db() as db:
            rows=self._check(db,story,rev,BEFORE+AFTER,flags)
            if 'render_start' not in rows or not (rows['render_start']['id']<rows['render']['id']<rows['final_file']['id']
                    <rows['encoded_cover']['id']<rows['final_view']['id']):raise ValueError('stale final checks')
            video=delivery.get('mp4Sha256')
            if (delivery.get('status')!='PASS' or delivery.get('exitCode')!=0 or delivery.get('revision')!=rev
                or not video or delivery.get('offsetMs')!=0 or delivery.get('holdMs')!=1000
                or delivery.get('coverSha256')!=json.loads(rows['cover_release']['details']).get('still')
                or any(json.loads(rows[k]['details']).get('mp4')!=video for k in AFTER)):
                raise ValueError('wrong or unverified video')
            db.execute("INSERT INTO claims VALUES(?,?,?,?,?,'RESERVED',NULL)",(story,platform,account,rev,video))
        return {'thumbnailOffset':0} if platform=='instagram' else {}
    def submitted(self,story,platform,account,external_id):
        if not external_id.strip():raise ValueError('missing remote ID')
        with self.db() as db:
            if not db.execute("UPDATE claims SET state='SUBMITTED',external_id=? WHERE story=? AND platform=? AND account=? AND state='RESERVED'",
                              (external_id,story,platform,account)).rowcount:raise ValueError('no open reservation')
