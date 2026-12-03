"""Synthetic-only CLI for operational data, transactional and source scoped."""
import argparse,hashlib,os
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
from enterprise.external_contract import HEADERS,MAX_BYTES,parse,validate,chunks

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
    run=conn.execute("INSERT INTO engineering.pipeline_run(batch_id,started_at,status,code_version) VALUES (%s,clock_timestamp(),'running','external-v1') RETURNING id",(batch,)).fetchone()[0]
    accepted=duplicates=rejected=0
    for i,row in enumerate(rows,1):
        conn.execute("INSERT INTO engineering.raw_record(batch_id,row_no,payload) VALUES (%s,%s,%s)",(batch,i,Jsonb(row)))
        try:
            values=validate(row,domain)
            key,code=values[:2]
            unit=conn.execute("SELECT id FROM core.business_unit WHERE code=%s",(code,)).fetchone()
            if not unit: raise ValueError("Unknown synthetic unit")
            uid=unit[0]
            if domain=="external_event":
                fact=(uid,*values[2:])
                prior=conn.execute("SELECT unit_id,observed_at,title,source_url,latitude,longitude,severity,probability,exposure_qar FROM engineering.external_signal WHERE dataset_id=%s AND external_key=%s",(silver,key)).fetchone()
                if prior:
                    if prior==fact: duplicates+=1; continue
                    raise ValueError("Conflicting event key")
                conn.execute("INSERT INTO engineering.external_signal(dataset_id,external_key,unit_id,observed_at,title,source_url,latitude,longitude,severity,probability,exposure_qar,batch_id,row_no) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",(silver,key,*fact,batch,i))
            else:
                title,url,body=values[2:]
                digest_body=hashlib.sha256(body.encode("utf-8")).hexdigest()
                prior=conn.execute("SELECT id FROM knowledge.document WHERE unit_id=%s AND content_sha256=%s",(uid,digest_body)).fetchone()
                if prior: duplicates+=1; continue
                did=conn.execute("INSERT INTO knowledge.document(unit_id,source_id,source_url,title,content_sha256,review_status) VALUES (%s,%s,%s,%s,%s,'pending') RETURNING id",(uid,sid,url,title,digest_body)).fetchone()[0]
                conn.execute("INSERT INTO engineering.document_origin VALUES (%s,%s,%s,%s)",(did,silver,batch,i))
                for ordinal,part in enumerate(chunks(body)):
                    conn.execute("INSERT INTO knowledge.chunk(document_id,ordinal,body) VALUES (%s,%s,%s)",(did,ordinal,part))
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
