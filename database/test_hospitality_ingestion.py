import uuid
from decimal import Decimal
from database.test_integrity import db
from enterprise.ingest_hospitality import ingest
def test_food_pipeline(db):
    code="SYNTH-"+uuid.uuid4().hex
    uid=db.execute("INSERT INTO core.business_unit(code,name) VALUES (%s,'Demo') RETURNING id",(code,)).fetchone()[0]
    lid=db.execute("INSERT INTO core.location(unit_id,code,name) VALUES (%s,'L','Demo') RETURNING id",(uid,)).fetchone()[0]
    db.execute("INSERT INTO hospitality.property(location_id,name) VALUES (%s,'Demo')",(lid,))
    db.execute("INSERT INTO core.product(sku,name,category) VALUES (%s,'Demo','food')",(code,))
    raw=("external_key,unit_code,location_code,day,product_key,quantity,unit_price_qar,unit_cost_qar\n"+f"A,{code},L,2026-06-01,{code},3,12.25,4.10\nA,{code},L,2026-06-01,{code},3,12.25,4.10\nB,{code},L,2026-06-01,{code},0,12,4\n").encode()
    out=ingest(db,raw,"test-"+code,"food_sale_line")
    assert (out["accepted"],out["duplicates"],out["quarantined"])==(1,1,1)
    assert db.execute("SELECT sold_units,revenue_qar,cost_qar,gross_profit_qar FROM analytics.ingested_food_monthly WHERE unit_id=%s",(uid,)).fetchone()==(3,Decimal("36.75"),Decimal("12.30"),Decimal("24.45"))
    assert ingest(db,raw,"test-"+code,"food_sale_line")["status"]=="duplicate_batch"
