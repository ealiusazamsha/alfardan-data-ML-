"""Fixed public datasets: fetch exact bytes, validate and publish one atomic snapshot."""
import hashlib,json,math
from datetime import datetime,timezone
import httpx

QATAR="https://www.data.gov.qa/api/explore/v2.1/catalog/datasets/"
SOURCES={
 "qatar_vehicle_registrations":QATAR+"vehicle-registration-transactions-by-plate-type-and-year/exports/json",
 "qatar_accommodation":QATAR+"accommodation-data-by-segment-date-and-key-metrics-supply-demand-occupancy-adr-revpar/exports/json",
 "qatar_hotel_guests":QATAR+"number-of-hotel-guests-and-nights-of-stay-by-month/exports/json",
 "usgs_earthquakes":"https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_week.geojson",
}
MAX_BYTES=50*1024*1024
MAX_ROWS=100000

def fetch(key):
    """Fetch a fixed URL, without credentials or redirects; never truncate an export."""
    with httpx.Client(timeout=30,follow_redirects=False,trust_env=False) as c:
        with c.stream("GET",SOURCES[key],headers={"Accept":"application/json","User-Agent":"AlfardanPublicData/1.0"}) as res:
            res.raise_for_status()
            body=bytearray()
            for part in res.iter_bytes():
                if len(body)+len(part)>MAX_BYTES: raise ValueError("Public export exceeds limit")
                body.extend(part)
    return bytes(body)

def decode(key,raw):
    """Preserve Qatar field names verbatim; normalize USGS coordinates and times."""
    if not 0<len(raw)<=MAX_BYTES: raise ValueError("Invalid response size")
    data=json.loads(raw)
    if key!="usgs_earthquakes":
        if not isinstance(data,list) or not data or len(data)>MAX_ROWS or any(not isinstance(r,dict) for r in data):
            raise ValueError("Unexpected Qatar export format")
        return data
    if not isinstance(data,dict) or data.get("type")!="FeatureCollection": raise ValueError("Invalid GeoJSON")
    features=data["features"]
    if len(features)>MAX_ROWS: raise ValueError("Too many features")
    rows=[];seen=set()
    for f in features:
        p=f["properties"];g=f["geometry"]
        if p.get("type")!="earthquake": continue
        if g["type"]!="Point": raise ValueError("Invalid geometry")
        lon,lat,depth=g["coordinates"]
        mag=p["mag"]
        if not all(type(x) in (int,float) and math.isfinite(x) for x in (lon,lat,depth,mag)): raise ValueError("Invalid event numeric field")
        if not -180<=lon<=180 or not -90<=lat<=90: raise ValueError("Invalid event coordinates")
        key_id=f["id"]
        if not isinstance(key_id,str) or key_id in seen: raise ValueError("Invalid or duplicate event ID")
        seen.add(key_id)
        rows.append({"event_id":key_id,"place":str(p.get("place") or "Unspecified"),"longitude":lon,"latitude":lat,"depth_km":depth,"magnitude":mag,"observed_at":datetime.fromtimestamp(p["time"]/1000,timezone.utc).isoformat(),"updated_at":datetime.fromtimestamp(p["updated"]/1000,timezone.utc).isoformat()})
    return rows

def publish(conn,key,raw,rows):
    """Atomically persist raw bytes and normalized records; identical bytes are idempotent."""
    from psycopg.types.json import Jsonb
    digest=hashlib.sha256(raw).hexdigest()
    found=conn.execute("INSERT INTO engineering.public_snapshot(source_key,source_url,sha256,raw_body,row_count) VALUES (%s,%s,%s,%s,%s) ON CONFLICT(source_key,sha256) DO NOTHING RETURNING id",(key,SOURCES[key],digest,raw,len(rows))).fetchone()
    if not found:
        sid=conn.execute("SELECT id FROM engineering.public_snapshot WHERE source_key=%s AND sha256=%s",(key,digest)).fetchone()[0]
        return {"snapshot_id":sid,"rows":len(rows),"duplicate":True}
    sid=found[0]
    with conn.cursor() as cur:
        with cur.copy("COPY engineering.public_observation(snapshot_id,row_no,payload) FROM STDIN") as copy:
            for i,row in enumerate(rows,1): copy.write_row((sid,i,Jsonb(row)))
    return {"snapshot_id":sid,"rows":len(rows),"duplicate":False}
