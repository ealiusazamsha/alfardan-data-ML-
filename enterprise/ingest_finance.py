"""Synthetic-only financial staging; no authoritative ledger posting."""
import argparse,hashlib,os
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
from enterprise.finance_contract import parse,validate_group,MAX_BYTES
def ingest(conn,raw,source):
    if not source.strip() or len(source)>128: raise ValueError("Invalid source")
    groups=parse(raw)
    digest=hashlib.sha256(raw).hexdigest()
    conn.execute("SELECT pg_advisory_xact_lock(684009)")
    sid=conn.execute("INSERT INTO engineering.source(name,kind) VALUES (%s,'csv') ON CONFLICT(name) DO UPDATE SET name=excluded.name RETURNING id",(source,)).fetchone()[0]
    def dataset(name):
        conn.execute("INSERT INTO engineering.dataset(source_id,name,classification) VALUES (%s,%s,'synthetic') ON CONFLICT(source_id,name) DO NOTHING",(sid,name))
        did,classification=conn.execute("SELECT id,classification FROM engineering.dataset WHERE source_id=%s AND name=%s",(sid,name)).fetchone()
        if classification!="synthetic": raise ValueError("Classification mismatch")
        return did
    bronze,silver=dataset("gl_raw_v1"),dataset("gl_curated_v1")
    batch=conn.execute("INSERT INTO engineering.ingestion_batch(dataset_id,content_sha256,object_uri) VALUES (%s,%s,%s) ON CONFLICT(dataset_id,content_sha256) DO NOTHING RETURNING id",(bronze,digest,"db:raw_object/sha256/"+digest)).fetchone()
    if not batch: return {"status":"duplicate_batch","sha256":digest}
    batch=batch[0]
    conn.execute("INSERT INTO engineering.raw_object(batch_id,content) VALUES (%s,%s)",(batch,raw))
    run=conn.execute("INSERT INTO engineering.pipeline_run(batch_id,started_at,status,code_version) VALUES (%s,clock_timestamp(),'running','gl-v1') RETURNING id",(batch,)).fetchone()[0]
    accepted=duplicates=rejected=journals=0
    for group in groups.values():
        for i,row in group:
            conn.execute("INSERT INTO engineering.raw_record(batch_id,row_no,payload) VALUES (%s,%s,%s)",(batch,i,Jsonb(row)))
        try:
            lines=validate_group(group)
            _,key,_,code,day,*_=lines[0]
            u=conn.execute("SELECT id FROM core.business_unit WHERE code=%s AND currency='QAR'",(code,)).fetchone()
            if not u: raise ValueError("Unknown QAR unit")
            uid=u[0]
            mapped=[]
            for i,_,line,_,_,account,debit,credit in lines:
                a=conn.execute("SELECT id FROM finance.account WHERE code=%s",(account,)).fetchone()
                if not a: raise ValueError("Unknown account")
                mapped.append((line,a[0],debit,credit,i))
            prior=conn.execute("SELECT unit_id,posted_on FROM engineering.imported_journal WHERE dataset_id=%s AND journal_key=%s",(silver,key)).fetchone()
            if prior:
                old=conn.execute("SELECT line_key,account_id,debit,credit FROM engineering.imported_journal_line WHERE dataset_id=%s AND journal_key=%s",(silver,key)).fetchall()
                if prior==(uid,day) and sorted(old)==sorted(x[:4] for x in mapped):
                    duplicates+=len(group); continue
                raise ValueError("Conflicting journal key")
            conn.execute("INSERT INTO engineering.imported_journal VALUES (%s,%s,%s,%s,%s)",(silver,key,uid,day,batch))
            for line,aid,debit,credit,i in mapped:
                conn.execute("INSERT INTO engineering.imported_journal_line VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",(silver,key,line,aid,debit,credit,batch,i))
            accepted+=len(group); journals+=1
        except ValueError as exc:
            rejected+=len(group)
            for i,row in group:
                conn.execute("INSERT INTO engineering.quarantine(run_id,row_no,payload,reason) VALUES (%s,%s,%s,%s)",(run,i,Jsonb(row),str(exc)))
    for rule,count in (("valid_journal_rows",rejected),("unique_journal_rows",duplicates)):
        conn.execute("INSERT INTO engineering.quality_result(run_id,rule,passed,failed_count) VALUES (%s,%s,%s,%s)",(run,rule,count==0,count))
    conn.execute("INSERT INTO engineering.lineage_edge(run_id,input_dataset_id,output_dataset_id) VALUES (%s,%s,%s)",(run,bronze,silver))
    conn.execute("UPDATE engineering.pipeline_run SET finished_at=clock_timestamp(),status=%s WHERE id=%s",("completed_with_issues" if rejected or duplicates else "completed",run))
    return {"status":"processed","batch_id":batch,"run_id":run,"received":sum(map(len,groups.values())),"accepted":accepted,"duplicates":duplicates,"quarantined":rejected,"accepted_journals":journals,"sha256":digest}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path);p.add_argument("--source",required=True)
    a=p.parse_args()
    with a.file.open("rb") as f: raw=f.read(MAX_BYTES+1)
    with psycopg.connect(os.environ["DATABASE_URL"]) as c: result=ingest(c,raw,a.source)
    print(result)
if __name__=="__main__": main()
