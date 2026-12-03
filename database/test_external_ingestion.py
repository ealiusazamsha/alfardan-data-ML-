import uuid
from database.test_integrity import db
from enterprise.ingest_external import ingest
def test_document_pending(db):
    unit="SYNTH-"+uuid.uuid4().hex
    uid=db.execute("INSERT INTO core.business_unit(code,name) VALUES (%s,'Demo') RETURNING id",(unit,)).fetchone()[0]
    raw=("external_key,unit_code,title,source_url,body\n"+f"D1,{unit},Synthetic memo,https://example.invalid/memo,Demo knowledge only\n").encode()
    out=ingest(db,raw,"test-"+unit,"knowledge_document")
    assert out["accepted"]==1
    assert db.execute("SELECT review_status FROM knowledge.document WHERE unit_id=%s",(uid,)).fetchone()[0]=="pending"
    assert ingest(db,raw,"test-"+unit,"knowledge_document")["status"]=="duplicate_batch"
