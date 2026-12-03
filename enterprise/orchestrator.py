"""Durable synthetic-only ingestion queue. No public upload or production data access."""
import argparse, hashlib, json, os
from pathlib import Path
from datetime import datetime,timezone
import psycopg
from psycopg.types.json import Jsonb
from enterprise import ingest_revenue, ingest_operational, ingest_automotive, ingest_hospitality, ingest_finance, ingest_external
from enterprise import revenue_contract, operational_contract, automotive_contract, hospitality_contract, finance_contract, external_contract
MAX_BYTES=revenue_contract.MAX_BYTES
ADAPTERS={"revenue":(revenue_contract,ingest_revenue),"finance":(finance_contract,ingest_finance)}
for contract,adapter in [(operational_contract,ingest_operational),(automotive_contract,ingest_automotive),(hospitality_contract,ingest_hospitality),(external_contract,ingest_external)]:
    for name in contract.HEADERS: ADAPTERS[name]=(contract,adapter)

def preflight(name,raw):
    contract,_=ADAPTERS[name]
    rows=contract.parse(raw) if name in ("revenue","finance") else contract.parse(raw,name)
    if name=="finance": rows=[r for group in rows.values() for _,r in group]
    if any(not row["unit_code"].strip().startswith("SYNTH-") for row in rows): raise ValueError("Synthetic unit identifiers required before storage")
    # This is a synthetic-use guard, not a PII detector.
    return len(rows)

def submit(conn,name,source,raw):
    if name not in ADAPTERS or not source.strip() or len(source)>128: raise ValueError("Invalid adapter or source")
    preflight(name,raw)
    digest=hashlib.sha256(raw).hexdigest()
    row=conn.execute("INSERT INTO engineering.ingestion_job(adapter,source_name,sha256,content) VALUES (%s,%s,%s,%s) ON CONFLICT(adapter,source_name,sha256) DO NOTHING RETURNING id",(name,source,digest,raw)).fetchone()
    if row: return {"job_id":row[0],"duplicate":False}
    row=conn.execute("SELECT id FROM engineering.ingestion_job WHERE adapter=%s AND source_name=%s AND sha256=%s",(name,source,digest)).fetchone()
    return {"job_id":row[0],"duplicate":True}

def dispatch(conn,name,source,raw):
    _,adapter=ADAPTERS[name]
    if name=="revenue": return adapter.ingest(conn,raw,source,"synthetic")
    if name=="finance": return adapter.ingest(conn,raw,source)
    return adapter.ingest(conn,raw,source,name)

def work_once(conn):
    # Row lock held until commit. A crash rolls back both adapter writes and claim.
    row=conn.execute("SELECT id,adapter,source_name,content,sha256,attempts FROM engineering.ingestion_job WHERE status='queued' ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1").fetchone()
    if not row: return None
    jid,name,source,raw,digest,attempts=row
    started=datetime.now(timezone.utc)
    attempt=attempts+1
    try:
        with conn.transaction():
            if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError("Checksum mismatch")
            result=dispatch(conn,name,source,raw)
            if result["status"]=="processed" and result["received"]!=result["accepted"]+result["duplicates"]+result["quarantined"]: raise ValueError("Reconciliation mismatch")
            conn.execute("SET CONSTRAINTS ALL IMMEDIATE")
        status,error="succeeded",None
    except (ValueError,UnicodeError,psycopg.Error) as exc:
        result=None
        status="failed"
        # Never persist raw exception details or SQL values.
        error=("db_"+(exc.sqlstate or "unknown")) if isinstance(exc,psycopg.Error) else "invalid_input"
    conn.execute("UPDATE engineering.ingestion_job SET status=%s,attempts=%s,finished_at=clock_timestamp(),result=%s,error_code=%s WHERE id=%s",(status,attempt,Jsonb(result) if result is not None else None,error,jid))
    conn.execute("INSERT INTO engineering.ingestion_attempt VALUES (%s,%s,%s,clock_timestamp(),%s,%s)",(jid,attempt,started,status,error))
    return {"job_id":jid,"status":status,"result":result,"error_code":error}

def retry(conn,jid):
    row=conn.execute("UPDATE engineering.ingestion_job SET status='queued',finished_at=NULL,error_code=NULL WHERE id=%s AND status='failed' AND attempts<3 RETURNING id",(jid,)).fetchone()
    return bool(row)

def status(conn,jid):
    row=conn.execute("SELECT id,adapter,status,attempts,result,error_code FROM engineering.ingestion_job WHERE id=%s",(jid,)).fetchone()
    return dict(zip(("job_id","adapter","status","attempts","result","error_code"),row)) if row else None

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="action",required=True)
    s=sub.add_parser("submit");s.add_argument("adapter",choices=ADAPTERS);s.add_argument("file",type=Path);s.add_argument("--source",required=True)
    sub.add_parser("work-once")
    for action in ("status","retry"): sub.add_parser(action).add_argument("job_id",type=int)
    args=p.parse_args()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        if args.action=="submit":
            with args.file.open("rb") as f: raw=f.read(MAX_BYTES+1)
            out=submit(conn,args.adapter,args.source,raw)
        elif args.action=="work-once": out=work_once(conn)
        elif args.action=="retry": out={"requeued":retry(conn,args.job_id)}
        else: out=status(conn,args.job_id)
    print(json.dumps(out,default=str))
if __name__=="__main__": main()
