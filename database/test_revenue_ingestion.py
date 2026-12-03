import uuid
from decimal import Decimal
from database.test_integrity import db
from enterprise.ingest_revenue import ingest
def test_ingestion_reconciliation(db):
    code="SYNTH-"+uuid.uuid4().hex
    db.execute("INSERT INTO core.business_unit(code,name) VALUES (%s,'test')",(code,))
    source="test-"+uuid.uuid4().hex
    raw=("external_key,unit_code,day,actual_qar,forecast_qar\n"+f"A,{code},2026-06-01,12.34,10\nA,{code},2026-06-01,12.34,10\nA,{code},2026-06-01,15,10\nB,{code},2026-02-30,1,2\n").encode()
    r=ingest(db,raw,source,"synthetic")
    assert (r["received"],r["accepted"],r["duplicates"],r["quarantined"])==(4,1,1,2)
    assert ingest(db,raw,source,"synthetic")["status"]=="duplicate_batch"
    assert db.execute("SELECT count(*) FROM engineering.raw_record WHERE batch_id=%s",(r["batch_id"],)).fetchone()[0]==4
    assert db.execute("SELECT count(*) FROM engineering.quarantine WHERE run_id=%s",(r["run_id"],)).fetchone()[0]==2
    assert db.execute("SELECT actual_qar FROM analytics.ingested_revenue_monthly WHERE unit_id=(SELECT id FROM core.business_unit WHERE code=%s)",(code,)).fetchone()[0]==Decimal("12.34")
