"""Read-only public snapshot APIs plus operator-authorized refresh."""
import os
import psycopg
from fastapi import APIRouter,Depends,HTTPException,Query
from enterprise.knowledge_api import operator
from enterprise.public_sources import SOURCES,fetch,decode,publish
from enterprise.public_analytics import profile,aggregate
router=APIRouter(prefix="/api/enterprise/public",tags=["Public observed data"])
def connect():
    return psycopg.connect(os.environ["DATABASE_URL"],connect_timeout=5)
def latest(c,key):
    if key not in SOURCES: raise HTTPException(404,"Unknown public source")
    row=c.execute("SELECT id,fetched_at,source_url,row_count FROM engineering.public_snapshot WHERE source_key=%s ORDER BY fetched_at DESC,id DESC LIMIT 1",(key,)).fetchone()
    if not row: raise HTTPException(404,"No observed data ingested; refresh source first")
    return row
def records(c,sid):
    return [r[0] for r in c.execute("SELECT payload FROM engineering.public_observation WHERE snapshot_id=%s ORDER BY row_no",(sid,))]
@router.post("/{key}/refresh",dependencies=[Depends(operator)])
def refresh(key:str):
    """Network acquisition precedes the atomic database transaction."""
    if key not in SOURCES: raise HTTPException(404,"Unknown public source")
    try:
        raw=fetch(key);rows=decode(key,raw)
        with connect() as c: return publish(c,key,raw,rows)
    except Exception:
        raise HTTPException(503,"Source refresh failed; previous snapshot preserved")
@router.get("/{key}/profile")
def describe(key:str):
    with connect() as c:
        sid,when,url,count=latest(c,key)
        return {"snapshot_id":sid,"fetched_at":when,"source_url":url,"row_count":count,"fields":profile(records(c,sid))}
@router.get("/{key}/rows")
def sample(key:str,offset:int=Query(0,ge=0),limit:int=Query(50,ge=1,le=200)):
    with connect() as c:
        sid,when,url,count=latest(c,key)
        rows=[r[0] for r in c.execute("SELECT payload FROM engineering.public_observation WHERE snapshot_id=%s ORDER BY row_no OFFSET %s LIMIT %s",(sid,offset,limit))]
        return {"snapshot_id":sid,"fetched_at":when,"source_url":url,"row_count":count,"rows":rows}
@router.get("/{key}/series")
def series(key:str,group:str,metric:str="",operation:str="count",filter_field:str|None=None,filter_value:str|None=None):
    try:
        with connect() as c:
            sid,when,url,count=latest(c,key)
            return {"snapshot_id":sid,"fetched_at":when,"source_url":url,"rows":aggregate(records(c,sid),group,metric,operation,filter_field,filter_value)}
    except ValueError: raise HTTPException(400,"Invalid analytical fields or grouping")
@router.get("/usgs_earthquakes/events")
def events(regional:bool=False,min_magnitude:float=Query(0,ge=-2,le=10)):
    with connect() as c:
        sid,when,url,count=latest(c,"usgs_earthquakes")
        rows=[r for r in records(c,sid) if r["magnitude"]>=min_magnitude and (not regional or (10<=r["latitude"]<=40 and 30<=r["longitude"]<=70))]
        return {"snapshot_id":sid,"fetched_at":when,"source_url":url,"rows":rows}
