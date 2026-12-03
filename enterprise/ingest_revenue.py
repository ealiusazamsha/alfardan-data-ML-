"""Local-only controlled revenue CSV ingestion. No HTTP uploads or automatic publication."""
import argparse
import hashlib
import os
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
from enterprise.revenue_contract import MAX_BYTES,parse,validate

def ingest(conn,raw,source,classification):
    if classification not in ("synthetic","restricted"): raise ValueError("Explicit classification required")
    if not source.strip() or len(source)>128: raise ValueError("Invalid source")
    rows=parse(raw)
    digest=hashlib.sha256(raw).hexdigest()
    conn.execute("SELECT pg_advisory_xact_lock(684009)")
    source_id=conn.execute("INSERT INTO engineering.source(name,kind) VALUES (%s,'csv') ON CONFLICT(name) DO UPDATE SET name=excluded.name RETURNING id",(source,)).fetchone()[0]
    def dataset(name):
        row=conn.execute("INSERT INTO engineering.dataset(source_id,name,classification) VALUES (%s,%s,%s) ON CONFLICT(source_id,name) DO NOTHING RETURNING id",(source_id,name,classification)).fetchone()
        if row: return row[0]
        found=conn.execute("SELECT id,classification FROM engineering.dataset WHERE source_id=%s AND name=%s",(source_id,name)).fetchone()
        if found[1]!=classification: raise ValueError("Classification mismatch")
        return found[0]
    bronze=dataset("revenue_raw_v1")
    silver=dataset("revenue_curated_v1")
    batch=conn.execute("INSERT INTO engineering.ingestion_batch(dataset_id,content_sha256,object_uri) VALUES (%s,%s,%s) ON CONFLICT(dataset_id,content_sha256) DO NOTHING RETURNING id",(bronze,digest,"db:raw_object/sha256/"+digest)).fetchone()
    if not batch: return {"status":"duplicate_batch","sha256":digest}
    batch=batch[0]
    conn.execute("INSERT INTO engineering.raw_object(batch_id,content) VALUES (%s,%s)",(batch,raw))
    run=conn.execute("INSERT INTO engineering.pipeline_run(batch_id,started_at,status,code_version) VALUES (%s,clock_timestamp(),'running','revenue-v1') RETURNING id",(batch,)).fetchone()[0]
    accepted=duplicate=rejected=0
    for i,row in enumerate(rows,1):
        conn.execute("INSERT INTO engineering.raw_record(batch_id,row_no,payload) VALUES (%s,%s,%s)",(batch,i,Jsonb(row)))
        try:
            key,code,day,actual,forecast=validate(row)
            unit=conn.execute("SELECT id FROM core.business_unit WHERE code=%s",(code,)).fetchone()
            if not unit: raise ValueError("Unknown business unit")
            if classification=="synthetic" and not code.startswith("SYNTH-"): raise ValueError("Synthetic data requires synthetic unit")
            if classification=="restricted" and code.startswith("SYNTH-"): raise ValueError("Restricted data cannot enter synthetic unit")
            existing=conn.execute("SELECT unit_id,day,actual_qar,forecast_qar FROM engineering.revenue_observation WHERE dataset_id=%s AND external_key=%s",(silver,key)).fetchone()
            if existing:
                if existing==(unit[0],day,actual,forecast): duplicate+=1; continue
                raise ValueError("Conflicting external key")
            conn.execute("INSERT INTO engineering.revenue_observation(dataset_id,external_key,unit_id,day,actual_qar,forecast_qar,batch_id,row_no) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",(silver,key,unit[0],day,actual,forecast,batch,i))
            accepted+=1
        except ValueError as exc:
            rejected+=1
            conn.execute("INSERT INTO engineering.quarantine(run_id,row_no,payload,reason) VALUES (%s,%s,%s,%s)",(run,i,Jsonb(row),str(exc)))
    for rule,count in (("valid_rows",rejected),("unique_rows",duplicate)):
        conn.execute("INSERT INTO engineering.quality_result(run_id,rule,passed,failed_count) VALUES (%s,%s,%s,%s)",(run,rule,count==0,count))
    conn.execute("INSERT INTO engineering.lineage_edge(run_id,input_dataset_id,output_dataset_id) VALUES (%s,%s,%s)",(run,bronze,silver))
    conn.execute("UPDATE engineering.pipeline_run SET finished_at=clock_timestamp(),status=%s WHERE id=%s",("completed_with_issues" if rejected or duplicate else "completed",run))
    return {"status":"processed","batch_id":batch,"run_id":run,"received":len(rows),"accepted":accepted,"duplicates":duplicate,"quarantined":rejected,"sha256":digest}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path)
    p.add_argument("--source",required=True)
    p.add_argument("--classification",choices=["synthetic","restricted"],required=True)
    args=p.parse_args()
    if args.classification=="restricted" and os.environ.get("ALLOW_RESTRICTED_INGEST")!="1": p.error("Restricted ingestion disabled pending deployment authorization")
    with args.file.open("rb") as f: raw=f.read(MAX_BYTES+1)
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        result=ingest(conn,raw,args.source,args.classification)
    print(result)
if __name__=="__main__": main()
