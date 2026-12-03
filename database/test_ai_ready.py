"""AI metadata, cosine retrieval and expanded non-owner access tests."""
import uuid
import psycopg
from psycopg import sql
from database.test_integrity import db, add, rejected, unit

def test_dataset_version(db):
    source=add(db,"INSERT INTO engineering.source(name,kind) VALUES (%s,'synthetic')",(uuid.uuid4().hex,))
    dataset=add(db,"INSERT INTO engineering.dataset(source_id,name,classification) VALUES (%s,'train','synthetic')",(source,))
    version=add(db,"INSERT INTO engineering.dataset_version(dataset_id,version,artifact_uri,content_sha256,row_count) VALUES (%s,'v1','file:///fixture.parquet',%s,100)",(dataset,'a'*64))
    rejected(db,"UPDATE engineering.dataset_version SET row_count=200 WHERE id=%s",(version,))
    rejected(db,"INSERT INTO engineering.dataset_version(dataset_id,version,artifact_uri,content_sha256,row_count) VALUES (%s,'v2','fixture','invalid',100)",(dataset,))

def test_vector_retrieval_and_scope(db):
    a,b=unit(db),unit(db)
    login="alfardan_test_"+uuid.uuid4().hex
    db.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(login)))
    db.execute(sql.SQL("GRANT alfardan_scoped_reader TO {}").format(sql.Identifier(login)))
    principal=add(db,"INSERT INTO governance.principal(subject) VALUES (%s)",(login,))
    role=add(db,"INSERT INTO governance.role(name) VALUES (%s)",(login,))
    db.execute("INSERT INTO governance.permission(resource,action) VALUES ('unit_data','read') ON CONFLICT DO NOTHING")
    perm=db.execute("SELECT id FROM governance.permission WHERE resource='unit_data' AND action='read'").fetchone()[0]
    db.execute("INSERT INTO governance.role_permission VALUES (%s,%s)",(role,perm))
    db.execute("INSERT INTO governance.assignment VALUES (%s,%s,%s)",(principal,role,a))
    model=add(db,"INSERT INTO knowledge.embedding_model(model_name,revision,dimensions) VALUES (%s,'fixture',384)",(login,))
    chunks=[]
    for u,state,digest in ((a,'approved','a'),(b,'approved','b'),(a,'pending','c')):
        doc=add(db,"INSERT INTO knowledge.document(unit_id,title,content_sha256,review_status) VALUES (%s,'fixture',%s,%s)",(u,digest*64,state))
        chunk=add(db,"INSERT INTO knowledge.chunk(document_id,ordinal,body) VALUES (%s,0,'fixture')",(doc,))
        chunks.append(chunk)
        db.execute("INSERT INTO knowledge.embedding(chunk_id,model_id,embedding) VALUES (%s,%s,%s::public.vector)",(chunk,model,"[1,"+",".join(["0"]*383)+"]"))
    for u in (a,b):
        db.execute("INSERT INTO risk.scenario(unit_id,name,assumptions) VALUES (%s,'fixture','{}')",(u,))
    db.execute(sql.SQL("SET SESSION AUTHORIZATION {}").format(sql.Identifier(login)))
    try:
        rows=db.execute("SELECT chunk_id, embedding <=> %s::public.vector AS distance FROM knowledge.embedding WHERE model_id=%s ORDER BY distance LIMIT 10",("[1,"+",".join(["0"]*383)+"]",model)).fetchall()
        assert rows==[(chunks[0],0.0)]
        assert db.execute("SELECT unit_id FROM risk.scenario WHERE unit_id IN (%s,%s)",(a,b)).fetchall()==[(a,)]
        rejected(db,"SELECT * FROM analytics.auto_sales_monthly",error=psycopg.errors.InsufficientPrivilege)
    finally:
        db.execute("RESET SESSION AUTHORIZATION")
