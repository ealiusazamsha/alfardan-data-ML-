import uuid
import pytest
from database.test_integrity import db
from enterprise.orchestrator import ADAPTERS,submit,work_once,status,retry
def test_registry(): assert len(ADAPTERS)==13
def test_queue(db):
    code="SYNTH-"+uuid.uuid4().hex
    db.execute("INSERT INTO core.business_unit(code,name) VALUES (%s,'Demo')",(code,))
    raw=("external_key,unit_code,day,actual_qar,forecast_qar\n"+f"A,{code},2026-06-01,12,10\n").encode()
    a=submit(db,"revenue",code,raw)
    assert submit(db,"revenue",code,raw)=={"job_id":a["job_id"],"duplicate":True}
    # Isolated test DB required: no unrelated queued jobs.
    out=work_once(db)
    assert out["job_id"]==a["job_id"] and out["status"]=="succeeded"
    assert status(db,a["job_id"])["result"]["accepted"]==1
    assert not retry(db,a["job_id"])
def test_preflight(db):
    with pytest.raises(ValueError): submit(db,"revenue","test",b"external_key,unit_code,day,actual_qar,forecast_qar\nA,REAL,2026-06-01,12,10\n")
