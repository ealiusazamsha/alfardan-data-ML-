"""Synthetic-only CLI for operational data, transactional and source scoped."""
import argparse,hashlib,os
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
from enterprise.hospitality_contract import HEADERS,MAX_BYTES,parse,validate

def ingest(conn,raw,source,domain):
    if not source.strip() or len(source)>128: raise ValueError("Invalid source")
    rows=parse(raw,domain)
    digest=hashlib.sha256(raw).hexdigest()
    conn.execute("SELECT pg_advisory_xact_lock(684009)")
    sid=conn.execute("INSERT INTO engineering.source(name,kind) VALUES (%s,'csv') ON CONFLICT(name) DO UPDATE SET name=excluded.name RETURNING id",(source,)).fetchone()[0]
    def dataset(name):
        conn.execute("INSERT INTO engineering.dataset(source_id,name,classification) VALUES (%s,%s,'synthetic') ON CONFLICT(source_id,name) DO NOTHING",(sid,name))
        did,classification=conn.execute("SELECT id,classification FROM engineering.dataset WHERE source_id=%s AND name=%s",(sid,name)).fetchone()
        if classification!="synthetic": raise ValueError("Dataset classification mismatch")
        return did
    bronze,silver=dataset(domain+"_raw_v1"),dataset(domain+"_curated_v1")
    row=conn.execute("INSERT INTO engineering.ingestion_batch(dataset_id,content_sha256,object_uri) VALUES (%s,%s,%s) ON CONFLICT(dataset_id,content_sha256) DO NOTHING RETURNING id",(bronze,digest,"db:raw_object/sha256/"+digest)).fetchone()
    if not row: return {"status":"duplicate_batch","sha256":digest}
    batch=row[0]
    conn.execute("INSERT INTO engineering.raw_object(batch_id,content) VALUES (%s,%s)",(batch,raw))
    run=conn.execute("INSERT INTO engineering.pipeline_run(batch_id,started_at,status,code_version) VALUES (%s,clock_timestamp(),'running','hospitality-v1') RETURNING id",(batch,)).fetchone()[0]
    accepted=duplicates=rejected=0
    for i,row in enumerate(rows,1):
        conn.execute("INSERT INTO engineering.raw_record(batch_id,row_no,payload) VALUES (%s,%s,%s)",(batch,i,Jsonb(row)))
        try:
            key,code,loc,day,subject,qty,amount,cost,end=validate(row,domain)
            if not code.startswith("SYNTH-"): raise ValueError("Only synthetic units permitted")
            ids=conn.execute("SELECT u.id,l.id FROM core.business_unit u JOIN core.location l ON l.unit_id=u.id WHERE u.code=%s AND l.code=%s",(code,loc)).fetchone()
            if not ids: raise ValueError("Unknown unit or location")
            if not conn.execute('SELECT 1 FROM hospitality.property WHERE location_id=%s',(ids[1],)).fetchone(): raise ValueError('Unknown hospitality property')
            if domain=='food_sale_line' and not conn.execute('SELECT 1 FROM core.product WHERE sku=%s',(subject,)).fetchone(): raise ValueError('Unknown product SKU')
            if domain=='maintenance_completed' and not conn.execute('SELECT 1 FROM hospitality.asset a JOIN hospitality.property p ON p.id=a.property_id WHERE p.location_id=%s AND a.code=%s',(ids[1],subject)).fetchone(): raise ValueError('Unknown property asset')
            values=(*ids,day,domain,subject,qty,amount,cost,end)
            prior=conn.execute("SELECT unit_id,location_id,day,domain,subject_key,quantity,amount_qar,cost_qar,end_day FROM engineering.hospitality_observation WHERE dataset_id=%s AND external_key=%s",(silver,key)).fetchone()
            if prior:
                if prior==values: duplicates+=1; continue
                raise ValueError("Conflicting external key")
            conn.execute("INSERT INTO engineering.hospitality_observation(dataset_id,external_key,unit_id,location_id,day,domain,subject_key,quantity,amount_qar,cost_qar,end_day,batch_id,row_no) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",(silver,key,*values,batch,i))
            accepted+=1
        except ValueError as exc:
            rejected+=1
            conn.execute("INSERT INTO engineering.quarantine(run_id,row_no,payload,reason) VALUES (%s,%s,%s,%s)",(run,i,Jsonb(row),str(exc)))
    for rule,count in (("valid_rows",rejected),("unique_rows",duplicates)):
        conn.execute("INSERT INTO engineering.quality_result(run_id,rule,passed,failed_count) VALUES (%s,%s,%s,%s)",(run,rule,count==0,count))
    conn.execute("INSERT INTO engineering.lineage_edge(run_id,input_dataset_id,output_dataset_id) VALUES (%s,%s,%s)",(run,bronze,silver))
    conn.execute("UPDATE engineering.pipeline_run SET finished_at=clock_timestamp(),status=%s WHERE id=%s",("completed_with_issues" if rejected or duplicates else "completed",run))
    return {"status":"processed","batch_id":batch,"run_id":run,"received":len(rows),"accepted":accepted,"duplicates":duplicates,"quarantined":rejected,"sha256":digest}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("domain",choices=HEADERS)
    p.add_argument("file",type=Path)
    p.add_argument("--source",required=True)
    args=p.parse_args()
    with args.file.open("rb") as f: raw=f.read(MAX_BYTES+1)
    with psycopg.connect(os.environ["DATABASE_URL"]) as c: result=ingest(c,raw,args.source,args.domain)
    print(result)
if __name__=="__main__": main()
