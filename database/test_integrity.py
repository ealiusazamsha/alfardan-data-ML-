import os
import uuid
import pytest
import psycopg
from database.migrate import migrate

@pytest.fixture
def db():
    migrate()
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        try:
            yield c
        finally:
            c.rollback()

def add(c,sql,args=()):
    return c.execute(sql+" RETURNING id",args).fetchone()[0]

def rejected(c,sql,args=(),error=psycopg.errors.CheckViolation):
    with pytest.raises(error):
        with c.transaction():
            c.execute(sql,args)

def unit(c):
    return add(c,"INSERT INTO core.business_unit(code,name) VALUES (%s,'test')",(uuid.uuid4().hex,))

def customer(c):
    return add(c,"INSERT INTO core.customer(external_key,display_name) VALUES (%s,'test')",(uuid.uuid4().hex,))

def location(c,u):
    return add(c,"INSERT INTO core.location(unit_id,code,name) VALUES (%s,%s,'test')",(u,uuid.uuid4().hex))

def test_balanced_posting(db):
    u=unit(db)
    j=add(db,"INSERT INTO finance.journal(unit_id,external_key,posted_on,status) VALUES (%s,%s,'2026-01-01','draft')",(u,uuid.uuid4().hex))
    a=add(db,"INSERT INTO finance.account(code,name,kind) VALUES (%s,'cash','asset')",(uuid.uuid4().hex,))
    b=add(db,"INSERT INTO finance.account(code,name,kind) VALUES (%s,'sales','revenue')",(uuid.uuid4().hex,))
    rejected(db,"UPDATE finance.journal SET status='posted' WHERE id=%s",(j,))
    db.execute("INSERT INTO finance.journal_line(journal_id,account_id,debit) VALUES (%s,%s,100)",(j,a))
    rejected(db,"UPDATE finance.journal SET status='posted' WHERE id=%s",(j,))
    db.execute("INSERT INTO finance.journal_line(journal_id,account_id,credit) VALUES (%s,%s,100)",(j,b))
    db.execute("UPDATE finance.journal SET status='posted' WHERE id=%s",(j,))
    assert db.execute("SELECT imbalance FROM analytics.journal_balance WHERE id=%s",(j,)).fetchone()[0]==0
    rejected(db,"DELETE FROM finance.journal_line WHERE journal_id=%s",(j,))
    rejected(db,"UPDATE finance.journal SET status='draft' WHERE id=%s",(j,))

def test_lead_consistency(db):
    l=location(db,unit(db))
    a,b=customer(db),customer(db)
    lead=add(db,"INSERT INTO automotive.lead(customer_id,location_id,created_at,channel,status) VALUES (%s,%s,now(),'web','won')",(a,l))
    rejected(db,"INSERT INTO automotive.sale_order(lead_id,customer_id,location_id,ordered_on,status) VALUES (%s,%s,%s,'2026-01-01','pending')",(lead,b,l),psycopg.errors.ForeignKeyViolation)
    db.execute("INSERT INTO automotive.sale_order(lead_id,customer_id,location_id,ordered_on,status) VALUES (%s,%s,%s,'2026-01-01','pending')",(lead,a,l))

def test_booking_overlap(db):
    l=location(db,unit(db))
    p=add(db,"INSERT INTO hospitality.property(location_id,name) VALUES (%s,'test')",(l,))
    t=add(db,"INSERT INTO hospitality.room_type(property_id,name) VALUES (%s,'test')",(p,))
    room=add(db,"INSERT INTO hospitality.room(type_id,code) VALUES (%s,'101')",(t,))
    a=customer(db)
    q="INSERT INTO hospitality.reservation(customer_id,room_id,arrival,departure,status) VALUES (%s,%s,%s,%s,%s)"
    db.execute(q,(a,room,'2026-01-01','2026-01-03','confirmed'))
    rejected(db,q,(a,room,'2026-01-02','2026-01-04','confirmed'),psycopg.errors.ExclusionViolation)
    db.execute(q,(a,room,'2026-01-03','2026-01-04','confirmed'))
    db.execute(q,(a,room,'2026-01-02','2026-01-04','cancelled'))
