"""Opt-in local operator endpoints; not production identity or authorization."""
import os,secrets
import psycopg
from fastapi import APIRouter,Depends,Header,HTTPException
from pydantic import BaseModel,Field
from typing import Literal
from enterprise.web_acquisition import acquire
from enterprise.public_rag import store,answer
router=APIRouter(prefix="/api/enterprise/knowledge",tags=["Public knowledge"])
def operator(authorization:str=Header(default="")):
    expected=os.environ.get("ALFARDAN_KNOWLEDGE_TOKEN","")
    if len(expected)<32 or not secrets.compare_digest(authorization,"Bearer "+expected):
        raise HTTPException(401,"Operator access required")
class Query(BaseModel):
    question:str=Field(min_length=1,max_length=1000)
    mode:Literal["knowledge","data_design"]="knowledge"
@router.post("/fetch",dependencies=[Depends(operator)])
def fetch_pages():
    if os.environ.get("ALFARDAN_PUBLIC_FETCH_ENABLED")!="1": raise HTTPException(403,"Public acquisition disabled")
    try:
        results=[]
        for url,digest,raw,text in acquire():
            with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
                sid=store(conn,url,digest,raw,text)
            results.append({"url":url,"snapshot_id":sid,"status":"pending_review" if sid else "duplicate"})
        return {"pages":results}
    except (ValueError,OSError,psycopg.Error,KeyError):
        raise HTTPException(503,"Acquisition failed; inspect local service configuration")
@router.post("/query",dependencies=[Depends(operator)])
def query(q:Query):
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            conn.execute("SET LOCAL statement_timeout='10s'")
            return answer(conn,q.question,q.mode)
    except Exception:
        raise HTTPException(503,"Knowledge query unavailable")
