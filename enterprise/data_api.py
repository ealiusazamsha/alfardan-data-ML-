"""Local operator-only ingestion and source-scoped analytics endpoints."""
import os,csv
from datetime import date
from typing import Annotated
import psycopg
from fastapi import APIRouter,Depends,HTTPException,Request,Query
from enterprise.knowledge_api import operator
from enterprise.orchestrator import ADAPTERS,MAX_BYTES,submit,status,retry
from enterprise.sales_analytics import sales_monthly,scope_list
router=APIRouter(prefix="/api/enterprise/data",tags=["Synthetic data operations"],dependencies=[Depends(operator)])

@router.get("/contracts")
def contracts():
    """Expose approved adapter headers, not AI-generated executable schemas."""
    return {"contracts":[{"adapter":n,"version":"v1","columns":list(c.FIELDS if n=="revenue" else c.HEADER if n=="finance" else c.HEADERS[n])} for n,(c,_) in ADAPTERS.items()]}

@router.post("/jobs",status_code=202)
async def upload(request:Request,adapter:str,source:Annotated[str,Query(min_length=1,max_length=128)]):
    """Bound request size before buffering. CSV only; never accept arbitrary files."""
    if adapter not in ADAPTERS: raise HTTPException(400,"Unknown adapter")
    if request.headers.get("content-type","").split(";")[0].strip().lower()!="text/csv":
        raise HTTPException(415,"CSV required")
    raw=bytearray()
    async for part in request.stream():
        if len(raw)+len(part)>MAX_BYTES: raise HTTPException(413,"File exceeds 10 MiB")
        raw.extend(part)
    # The existing synchronous PostgreSQL service runs in a thread pool.
    from starlette.concurrency import run_in_threadpool
    def enqueue():
        with psycopg.connect(os.environ["DATABASE_URL"]) as c:
            return submit(c,adapter,source,bytes(raw))
    try: return await run_in_threadpool(enqueue)
    except (ValueError,csv.Error): raise HTTPException(400,"CSV contract rejected")
    except (psycopg.Error,KeyError): raise HTTPException(503,"Queue unavailable")

@router.get("/jobs/{jid}")
def job(jid:int):
    """Return safe metadata only, excluding original file bytes."""
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as c:
            result=status(c,jid)
        if result is None: raise HTTPException(404,"Unknown job")
        return result
    except (psycopg.Error,KeyError): raise HTTPException(503,"Queue unavailable")

@router.post("/jobs/{jid}/retry")
def retry_job(jid:int):
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        return {"requeued":retry(c,jid)}

@router.get("/sales/scopes")
def scopes():
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        c.execute("SET TRANSACTION READ ONLY")
        return {"scopes":scope_list(c)}

@router.get("/sales/monthly")
def monthly(dataset_id:int,unit_id:int,start:date,end:date):
    """Explicit dataset and unit scope prevents duplicate-source aggregation."""
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as c:
            c.execute("SET TRANSACTION READ ONLY")
            c.execute("SET LOCAL statement_timeout='10s'")
            return sales_monthly(c,dataset_id,unit_id,start,end)
    except ValueError: raise HTTPException(400,"Invalid scope or period")
    except (psycopg.Error,KeyError): raise HTTPException(503,"Analytics unavailable")
