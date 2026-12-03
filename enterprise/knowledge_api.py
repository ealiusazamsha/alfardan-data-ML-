"""Opt-in local operator endpoints; not production identity or authorization."""
import os,secrets
import psycopg
from fastapi import APIRouter,Depends,Header,HTTPException
from pydantic import BaseModel,Field
from typing import Literal
from enterprise.public_rag import answer,review
from enterprise.knowledge_worker import submit,retry
router=APIRouter(prefix="/api/enterprise/knowledge",tags=["Public knowledge"])
def operator(authorization:str=Header(default="")):
    expected=os.environ.get("ALFARDAN_KNOWLEDGE_TOKEN","")
    if len(expected)<32 or not secrets.compare_digest(authorization,"Bearer "+expected):
        raise HTTPException(401,"Operator access required")
class Query(BaseModel):
    question:str=Field(min_length=1,max_length=1000)
    mode:Literal["knowledge","data_design"]="knowledge"
@router.post("/fetch",status_code=202,dependencies=[Depends(operator)])
def fetch_pages():
    """Queue a public acquisition; the worker performs all network requests."""
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            return submit(conn,"fetch")
    except PermissionError:
        raise HTTPException(403,"Public acquisition disabled")
    except (psycopg.Error,KeyError):
        raise HTTPException(503,"Job queue unavailable")

@router.post("/query",dependencies=[Depends(operator)])
def query(q:Query):
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            conn.execute("SET LOCAL statement_timeout='10s'")
            return answer(conn,q.question,q.mode)
    except Exception:
        raise HTTPException(503,"Knowledge query unavailable")

# Operator review and indexing are separate, explicit requests.
class Review(BaseModel):
    decision:Literal["approved","rejected"]
    reason:str=Field(min_length=1,max_length=500)

@router.get("/snapshots",dependencies=[Depends(operator)])
def snapshots():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            rows=conn.execute("SELECT s.id,s.url,s.fetched_at,s.review_status,count(p.id) FROM knowledge.web_snapshot s LEFT JOIN knowledge.web_passage p ON p.snapshot_id=s.id GROUP BY s.id ORDER BY s.id DESC LIMIT 50").fetchall()
            return {"snapshots":[dict(zip(("id","url","fetched_at","review_status","passages"),r)) for r in rows]}
    except (psycopg.Error,KeyError):
        raise HTTPException(503,"Snapshot registry unavailable")

@router.get("/snapshots/{sid}/passages",dependencies=[Depends(operator)])
def passages(sid:int):
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            rows=conn.execute("SELECT ordinal,body FROM knowledge.web_passage WHERE snapshot_id=%s ORDER BY ordinal LIMIT 250",(sid,)).fetchall()
            return {"passages":[{"ordinal":r[0],"body":r[1]} for r in rows]}
    except (psycopg.Error,KeyError):
        raise HTTPException(503,"Passage registry unavailable")

@router.post("/snapshots/{sid}/review",dependencies=[Depends(operator)])
def review_page(sid:int,body:Review):
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            review(conn,sid,body.decision,body.reason)
        return {"status":body.decision}
    except ValueError:
        raise HTTPException(400,"Invalid review")
    except (psycopg.Error,KeyError):
        raise HTTPException(503,"Review unavailable")

@router.post("/snapshots/{sid}/index",status_code=202,dependencies=[Depends(operator)])
def index_page(sid:int):
    """Queue approved snapshot indexing; do not block the HTTP request."""
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            return submit(conn,"index",sid)
    except ValueError:
        raise HTTPException(409,"Approved snapshot required")
    except (psycopg.Error,KeyError):
        raise HTTPException(503,"Job queue unavailable")

@router.get("/jobs",dependencies=[Depends(operator)])
def jobs():
    """Return sanitized job history without raw content or credentials."""
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            rows=conn.execute("SELECT id,kind,snapshot_id,status,attempts,result,error_code FROM knowledge.web_job ORDER BY id DESC LIMIT 50").fetchall()
            return {"jobs":[dict(zip(("id","kind","snapshot_id","status","attempts","result","error_code"),r)) for r in rows]}
    except (psycopg.Error,KeyError):
        raise HTTPException(503,"Job history unavailable")

@router.post("/jobs/{jid}/retry",dependencies=[Depends(operator)])
def retry_job(jid:int):
    """Requeue failed jobs only, up to three attempts."""
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            return {"requeued":retry(conn,jid)}
    except (psycopg.Error,KeyError):
        raise HTTPException(503,"Retry unavailable")
