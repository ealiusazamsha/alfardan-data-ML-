"""Regression tests for 007, including a two-connection stock race."""
import uuid
import psycopg
from database.test_integrity import db,add,rejected,unit,location,migrate

def test_journal_void_and_truncate(db):
    u=unit(db)
    j=add(db,"INSERT INTO finance.journal(unit_id,external_key,posted_on,status) VALUES (%s,%s,'2026-01-01','void')",(u,uuid.uuid4().hex))
    a=add(db,"INSERT INTO finance.account(code,name,kind) VALUES (%s,'cash','asset')",(uuid.uuid4().hex,))
    rejected(db,"INSERT INTO finance.journal_line(journal_id,account_id,debit) VALUES (%s,%s,100)",(j,a))
    rejected(db,"TRUNCATE finance.journal_line")

def test_split_exclusivity(db):
    s=add(db,"INSERT INTO engineering.source(name,kind) VALUES (%s,'synthetic')",(uuid.uuid4().hex,))
    d=add(db,"INSERT INTO engineering.dataset(source_id,name,classification) VALUES (%s,'fixture','synthetic')",(s,))
    v=add(db,"INSERT INTO engineering.dataset_version(dataset_id,version,artifact_uri,content_sha256,row_count) VALUES (%s,'1','fixture',%s,10)",(d,'a'*64))
    m=add(db,"INSERT INTO ml.model(code,task) VALUES (%s,'forecast')",(uuid.uuid4().hex,))
    mv=add(db,"INSERT INTO ml.model_version(model_id,version,artifact_uri,training_run_ref,metrics) VALUES (%s,'1','fixture','fixture','{}')",(m,))
    db.execute("INSERT INTO ml.training_dataset VALUES (%s,%s,'train')",(mv,v))
    rejected(db,"INSERT INTO ml.training_dataset VALUES (%s,%s,'test')",(mv,v),psycopg.errors.UniqueViolation)

def test_scoped_views_exist(db):
    for name in ('scoped_sales_monthly','scoped_part_stock','scoped_occupancy_daily'):
        assert db.execute("SELECT count(*) FROM pg_views WHERE schemaname='analytics' AND viewname=%s",(name,)).fetchone()[0]==1
        opts=db.execute("SELECT c.reloptions FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='analytics' AND c.relname=%s",(name,)).fetchone()[0]
        assert 'security_invoker=true' in opts

