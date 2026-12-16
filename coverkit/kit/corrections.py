"""Persist correction reservations before work. Never infer success after a crash."""
from pathlib import Path
import sqlite3,contextlib

STEPS=('reposition','alternate','layout_or_copy')
def run(database,story,directory,callback):
    path=Path(database).resolve()
    if path.is_relative_to(Path(directory).resolve()) or not isinstance(story,str) or not story.strip():
        raise ValueError('Need durable external state and a stable story ID')
    with contextlib.closing(sqlite3.connect(path,timeout=20,isolation_level=None)) as db:
        db.execute('PRAGMA synchronous=FULL')
        db.execute('CREATE TABLE IF NOT EXISTS budget(story TEXT PRIMARY KEY,n INTEGER,state TEXT)')
        while True:
            db.execute('BEGIN IMMEDIATE')
            db.execute("INSERT OR IGNORE INTO budget VALUES(?,0,'open')",(story,))
            n,state=db.execute('SELECT n,state FROM budget WHERE story=?',(story,)).fetchone()
            if state!='open' or n>=3:
                db.commit()
                return dict(attempts=n,state=state,exitCode=3)
            db.execute("UPDATE budget SET n=n+1,state='inflight' WHERE story=?",(story,))
            db.commit()
            # Never keep a DB write lock across a correction or inference.
            outcome=callback(STEPS[n],n+1)
            if outcome not in ('PASS','RETRY','REVIEW','ERROR'):raise ValueError('Unknown correction result')
            state={'PASS':'corrected','RETRY':'quarantined' if n==2 else 'open',
                   'REVIEW':'hold','ERROR':'error'}[outcome]
            db.execute("UPDATE budget SET state=? WHERE story=? AND n=? AND state='inflight'",(state,story,n+1))
            if state!='open':return dict(attempts=n+1,state=state,exitCode={'PASS':0,'ERROR':2}.get(outcome,3))

def recover(database,story,attempt):
    """Call only after the worker lease is revoked. A crashed attempt remains spent."""
    with contextlib.closing(sqlite3.connect(database,isolation_level=None)) as db:
        return db.execute("""UPDATE budget SET state=CASE WHEN n>=3 THEN 'quarantined' ELSE 'open' END
          WHERE story=? AND n=? AND state='inflight'""",(story,attempt)).rowcount==1
