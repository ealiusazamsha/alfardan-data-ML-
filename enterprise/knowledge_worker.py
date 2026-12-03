"""Durable public acquisition/index worker; bounded leases and fenced publication.

Run as a separate trusted local process. Network work occurs outside DB transactions.
A stale worker cannot publish results after its claim has expired or been replaced.
"""
import argparse, json, os, time, uuid
import psycopg
from psycopg.types.json import Jsonb
from enterprise.web_acquisition import acquire
from enterprise.public_rag import store, embed

LEASE_SECONDS=1800
MAX_ATTEMPTS=3

def submit(conn,kind,sid=None):
    """Register one active job per operation; never perform network work in HTTP."""
    if kind not in ("fetch","index") or (kind=="fetch")!=(sid is None):
        raise ValueError("Invalid job")
    if kind=="fetch" and os.environ.get("ALFARDAN_PUBLIC_FETCH_ENABLED")!="1":
        raise PermissionError("Acquisition disabled")
    if kind=="index" and not conn.execute("SELECT 1 FROM knowledge.web_snapshot WHERE id=%s AND review_status='approved'",(sid,)).fetchone():
        raise ValueError("Approved snapshot required")
    # Serialize submission to handle races between multiple operator requests.
    conn.execute("SELECT pg_advisory_xact_lock(684015)")
    row=conn.execute("SELECT id FROM knowledge.web_job WHERE kind=%s AND snapshot_id IS NOT DISTINCT FROM %s AND status IN ('queued','running')",(kind,sid)).fetchone()
    if row: return {"job_id":row[0],"deduplicated":True}
    row=conn.execute("INSERT INTO knowledge.web_job(kind,snapshot_id) VALUES (%s,%s) RETURNING id",(kind,sid)).fetchone()
    return {"job_id":row[0],"deduplicated":False}

def recover(conn):
    """Expire abandoned claims; retain the attempt record and enforce retry limit."""
    rows=conn.execute("SELECT id,attempts,started_at FROM knowledge.web_job WHERE status='running' AND lease_until<=clock_timestamp() FOR UPDATE SKIP LOCKED").fetchall()
    for jid,n,started in rows:
        conn.execute("INSERT INTO knowledge.web_job_attempt VALUES (%s,%s,%s,clock_timestamp(),'expired','lease_expired')",(jid,n,started))
        conn.execute("UPDATE knowledge.web_job SET status='failed',finished_at=clock_timestamp(),lease_until=NULL,claim_token=NULL,error_code='lease_expired' WHERE id=%s",(jid,))
    return len(rows)

def claim(conn):
    """Claim one queued job; commit before initiating external I/O."""
    recover(conn)
    row=conn.execute("SELECT id,kind,snapshot_id,attempts FROM knowledge.web_job WHERE status='queued' AND attempts<3 ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1").fetchone()
    if not row: return None
    jid,kind,sid,n=row
    token=uuid.uuid4()
    conn.execute("UPDATE knowledge.web_job SET status='running',attempts=attempts+1,started_at=clock_timestamp(),lease_until=clock_timestamp()+%s*interval '1 second',claim_token=%s WHERE id=%s",(LEASE_SECONDS,token,jid))
    return jid,kind,sid,n+1,token

def prepare(url,job):
    """Fetch bounded HTML or compute embeddings; do not hold a DB write lock."""
    jid,kind,sid,n,token=job
    if kind=="fetch":
        if os.environ.get("ALFARDAN_PUBLIC_FETCH_ENABLED")!="1": raise PermissionError("Acquisition disabled")
        pages=list(acquire())
        if not pages: raise ValueError("No permitted pages acquired")
        return pages
    model=os.environ.get("ALFARDAN_EMBED_MODEL")
    if not model: raise ValueError("Embedding model not configured")
    with psycopg.connect(url) as c:
        rows=c.execute("SELECT p.id,p.body FROM knowledge.web_passage p JOIN knowledge.web_snapshot s ON s.id=p.snapshot_id WHERE s.id=%s AND s.review_status='approved' ORDER BY p.ordinal LIMIT 251",(sid,)).fetchall()
    if not rows or len(rows)>250: raise ValueError("Snapshot not approved or exceeds limit")
    # Batches avoid unbounded per-passage network overhead and memory usage.
    from enterprise.public_rag import embed_many
    vectors=[]
    for offset in range(0,len(rows),16):
        group=rows[offset:offset+16]
        vectors.extend(zip([r[0] for r in group],embed_many([r[1] for r in group],model)))
    return model,vectors

def finish(conn,job,prepared=None,error=None):
    """Publish atomically only while the claim remains valid; redact failures."""
    jid,kind,sid,n,token=job
    row=conn.execute("SELECT started_at FROM knowledge.web_job WHERE id=%s AND status='running' AND claim_token=%s AND lease_until>clock_timestamp() FOR UPDATE",(jid,token)).fetchone()
    if not row: return False
    try:
        with conn.transaction():
            if error: raise ValueError(error)
            if kind=="fetch":
                result={"pages":[{"url":u,"snapshot_id":store(conn,u,d,raw,text)} for u,d,raw,text in prepared]}
            else:
                # Lock the review state so rejection cannot race publication.
                if not conn.execute("SELECT id FROM knowledge.web_snapshot WHERE id=%s AND review_status='approved' FOR UPDATE",(sid,)).fetchone():
                    raise ValueError("Approval revoked")
                model,vectors=prepared
                for pid,vector in vectors:
                    conn.execute("UPDATE knowledge.web_passage SET embedding=%s::public.vector,embedding_model=%s WHERE id=%s AND snapshot_id=%s",(vector,model,pid,sid))
                result={"indexed":len(vectors),"snapshot_id":sid,"model":model}
        status="succeeded"
    except (ValueError,psycopg.Error):
        result=None
        status="failed"
        error=error or "publication_failed"
    conn.execute("UPDATE knowledge.web_job SET status=%s,finished_at=clock_timestamp(),lease_until=NULL,claim_token=NULL,result=%s,error_code=%s WHERE id=%s",(status,Jsonb(result) if result is not None else None,error,jid))
    conn.execute("INSERT INTO knowledge.web_job_attempt VALUES (%s,%s,%s,clock_timestamp(),%s,%s)",(jid,n,row[0],status,error))
    return True

def work_once(url):
    """One independently committed claim, followed by prepare and fenced finish."""
    with psycopg.connect(url) as c: job=claim(c)
    if not job: return False
    try:
        prepared=prepare(url,job)
    except Exception:
        # Do not log fetched content, secrets, raw SQL or model prompts.
        with psycopg.connect(url) as c: finish(c,job,error="preparation_failed")
    else:
        with psycopg.connect(url) as c: finish(c,job,prepared)
    return True

def retry(conn,jid):
    """Explicit bounded retry; an active duplicate must not be created."""
    conn.execute("SELECT pg_advisory_xact_lock(684015)")
    return bool(conn.execute("""UPDATE knowledge.web_job j SET status='queued',finished_at=NULL,error_code=NULL
 WHERE j.id=%s AND j.status='failed' AND j.attempts<3 AND NOT EXISTS
 (SELECT 1 FROM knowledge.web_job a WHERE a.kind=j.kind AND a.snapshot_id IS NOT DISTINCT FROM j.snapshot_id AND a.status IN ('queued','running'))
 RETURNING id""",(jid,)).fetchone())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--once",action="store_true")
    args=p.parse_args()
    url=os.environ["DATABASE_URL"]
    if args.once:
        print(json.dumps({"worked":work_once(url)}))
        return
    while True:
        if not work_once(url): time.sleep(2)
if __name__=="__main__": main()
