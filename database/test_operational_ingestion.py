import uuid,hashlib
from decimal import Decimal
from database.test_integrity import db
from enterprise.ingest_operational import ingest
def test_operational_pipeline(db):
    code="SYNTH-"+uuid.uuid4().hex
    uid=db.execute("INSERT INTO core.business_unit(code,name) VALUES (%s,'Demo') RETURNING id",(code,)).fetchone()[0]
    db.execute("INSERT INTO core.location(unit_id,code,name) VALUES (%s,'L1','Demo hotel')",(uid,))
    raw=("external_key,unit_code,location_code,day,occupied_nights,available_nights,revenue_qar\n"+f"A,{code},L1,2026-06-01,7,10,700\nA,{code},L1,2026-06-01,7,10,700\nB,{code},L1,2026-06-01,11,10,700\n").encode()
    source="test-"+uuid.uuid4().hex
    out=ingest(db,raw,source,"room_occupancy")
    assert (out["accepted"],out["duplicates"],out["quarantined"])==(1,1,1)
    original=db.execute("SELECT content FROM engineering.raw_object WHERE batch_id=%s",(out["batch_id"],)).fetchone()[0]
    assert hashlib.sha256(original).hexdigest()==out["sha256"]
    assert db.execute("SELECT units,capacity,revenue_qar,occupancy_ratio FROM analytics.ingested_operational_daily WHERE unit_id=%s",(uid,)).fetchone()==(7,10,Decimal("700"),Decimal(".7"))
    assert ingest(db,raw,source,"room_occupancy")["status"]=="duplicate_batch"
