"""Migration 005: inventory, audit protection and actual non-owner RLS."""
import uuid
import psycopg
from psycopg import sql
from database.test_integrity import db, add, rejected, unit, location

def test_inventory_ledger(db):
    loc=location(db,unit(db))
    prod=add(db,"INSERT INTO core.product(sku,name,category) VALUES (%s,'part','part')",(uuid.uuid4().hex,))
    part=add(db,"INSERT INTO automotive.part(product_id,reorder_level) VALUES (%s,2)",(prod,))
    q="INSERT INTO automotive.part_movement(part_id,location_id,occurred_at,quantity_delta) VALUES (%s,%s,now(),%s)"
    rejected(db,q,(part,loc,-1))
    mid=add(db,q,(part,loc,10))
    db.execute(q,(part,loc,-7))
    rejected(db,q,(part,loc,-4))
    assert db.execute("SELECT on_hand FROM automotive.part_balance WHERE part_id=%s AND location_id=%s",(part,loc)).fetchone()[0]==3
    assert db.execute("SELECT on_hand FROM analytics.part_stock WHERE part_id=%s AND location_id=%s",(part,loc)).fetchone()[0]==3
    rejected(db,"DELETE FROM automotive.part_movement WHERE id=%s",(mid,))

def test_audit_append_only(db):
    event=add(db,"INSERT INTO governance.audit_event(action,resource,outcome) VALUES ('test','test','ok')")
    rejected(db,"UPDATE governance.audit_event SET outcome='changed' WHERE id=%s",(event,))
    rejected(db,"DELETE FROM governance.audit_event WHERE id=%s",(event,))

def test_scoped_reader(db):
    a,b=unit(db),unit(db)
    loc_a,loc_b=location(db,a),location(db,b)
    login="alfardan_test_"+uuid.uuid4().hex
    db.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(login)))
    db.execute(sql.SQL("GRANT alfardan_scoped_reader TO {}").format(sql.Identifier(login)))
    principal=add(db,"INSERT INTO governance.principal(subject) VALUES (%s)",(login,))
    role=add(db,"INSERT INTO governance.role(name) VALUES (%s)",(login,))
    db.execute("INSERT INTO governance.permission(resource,action) VALUES ('unit_data','read') ON CONFLICT DO NOTHING")
    permission=db.execute("SELECT id FROM governance.permission WHERE resource='unit_data' AND action='read'").fetchone()[0]
    db.execute("INSERT INTO governance.role_permission VALUES (%s,%s)",(role,permission))
    db.execute("INSERT INTO governance.assignment VALUES (%s,%s,%s)",(principal,role,a))
    doc_a=add(db,"INSERT INTO knowledge.document(unit_id,title,content_sha256,review_status) VALUES (%s,'allowed',%s,'approved')",(a,'a'*64))
    doc_b=add(db,"INSERT INTO knowledge.document(unit_id,title,content_sha256,review_status) VALUES (%s,'denied',%s,'approved')",(b,'b'*64))
    pending=add(db,"INSERT INTO knowledge.document(unit_id,title,content_sha256,review_status) VALUES (%s,'pending',%s,'pending')",(a,'c'*64))
    for doc in (doc_a,doc_b,pending):
        db.execute("INSERT INTO knowledge.chunk(document_id,ordinal,body) VALUES (%s,0,'test')",(doc,))
    db.execute(sql.SQL("SET SESSION AUTHORIZATION {}").format(sql.Identifier(login)))
    try:
        assert db.execute("SELECT id FROM core.location WHERE id IN (%s,%s)",(loc_a,loc_b)).fetchall()==[(loc_a,)]
        assert db.execute("SELECT document_id FROM knowledge.chunk WHERE document_id IN (%s,%s,%s)",(doc_a,doc_b,pending)).fetchall()==[(doc_a,)]
        rejected(db,"SELECT * FROM governance.audit_event",error=psycopg.errors.InsufficientPrivilege)
        rejected(db,"UPDATE core.location SET name='changed' WHERE id=%s",(loc_a,),psycopg.errors.InsufficientPrivilege)
    finally:
        db.execute("RESET SESSION AUTHORIZATION")
