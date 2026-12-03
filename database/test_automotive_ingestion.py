import uuid
from database.test_integrity import db
from enterprise.ingest_automotive import ingest
def test_stock_pipeline(db):
    suffix=uuid.uuid4().hex
    code="SYNTH-"+suffix
    uid=db.execute("INSERT INTO core.business_unit(code,name) VALUES (%s,'Demo') RETURNING id",(code,)).fetchone()[0]
    db.execute("INSERT INTO core.location(unit_id,code,name) VALUES (%s,'L','Demo')",(uid,))
    pid=db.execute("INSERT INTO core.product(sku,name,category) VALUES (%s,'Demo','parts') RETURNING id",(code,)).fetchone()[0]
    db.execute("INSERT INTO automotive.part(product_id,reorder_level) VALUES (%s,1)",(pid,))
    raw=("external_key,unit_code,location_code,day,part_key,quantity_delta\n"+f"A,{code},L,2026-06-01,{code},10\nB,{code},L,2026-06-02,{code},-3\nB,{code},L,2026-06-02,{code},-3\nC,{code},L,2026-06-03,{code},0\n").encode()
    result=ingest(db,raw,"test-"+suffix,"stock_movement")
    assert (result["accepted"],result["duplicates"],result["quarantined"])==(2,1,1)
    assert db.execute("SELECT net_movement FROM analytics.ingested_stock_net_movement WHERE unit_id=%s",(uid,)).fetchone()[0]==7
    assert ingest(db,raw,"test-"+suffix,"stock_movement")["status"]=="duplicate_batch"
