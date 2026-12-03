"""Run only on disposable PostgreSQL, with no other active knowledge workers."""
from database.test_integrity import db
from enterprise.knowledge_worker import submit,claim,finish,retry,recover
def test_job_fencing(db,monkeypatch):
    monkeypatch.setenv("ALFARDAN_PUBLIC_FETCH_ENABLED","1")
    j=submit(db,"fetch")["job_id"]
    assert submit(db,"fetch")["job_id"]==j
    old=claim(db)
    assert old[0]==j
    db.execute("UPDATE knowledge.web_job SET lease_until=clock_timestamp()-interval '1 second' WHERE id=%s",(j,))
    assert recover(db)==1
    assert retry(db,j)
    new=claim(db)
    assert not finish(db,old,[])
    assert finish(db,new,error="fixture_failure")
    assert db.execute("SELECT attempts,status FROM knowledge.web_job WHERE id=%s",(j,)).fetchone()==(2,"failed")
