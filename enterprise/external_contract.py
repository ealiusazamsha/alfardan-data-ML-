"""Offline synthetic source records. No network fetch, PDF extraction or inference."""
import csv,io,re
from datetime import datetime
from decimal import Decimal
from urllib.parse import urlsplit
from enterprise.automotive_contract import ident,money
from enterprise.revenue_contract import MAX_BYTES,MAX_ROWS
HEADERS={
 "external_event":("external_key","unit_code","observed_at","title","source_url","latitude","longitude","severity","probability","exposure_qar"),
 "knowledge_document":("external_key","unit_code","title","source_url","body"),
}
def parse(raw,domain):
    if domain not in HEADERS or len(raw)>MAX_BYTES: raise ValueError("Invalid domain or file size")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames!=list(HEADERS[domain]): raise ValueError("Unexpected CSV header")
    rows=[]
    for i,row in enumerate(reader,1):
        if i>MAX_ROWS or None in row or any(v is None for v in row.values()): raise ValueError("Malformed CSV or row limit")
        rows.append(row)
    if not rows: raise ValueError("Empty dataset")
    return rows
def number(v,lo,hi):
    if not re.fullmatch(r"-?\d{1,3}(\.\d{1,8})?",v): raise ValueError("Invalid decimal")
    x=Decimal(v)
    if not lo<=x<=hi: raise ValueError("Decimal out of range")
    return x
def validate(row,domain):
    key,unit=ident(row["external_key"]),ident(row["unit_code"])
    if not unit.startswith("SYNTH-"): raise ValueError("Synthetic unit required")
    title=row["title"].strip()
    url=row["source_url"].strip()
    u=urlsplit(url)
    if not 1<=len(title)<=500 or "\x00" in title: raise ValueError("Invalid title")
    if len(url)>2048 or u.scheme!="https" or u.hostname!="example.invalid" or u.username or u.password: raise ValueError("Synthetic provenance URL required")
    if domain=="knowledge_document":
        body=row["body"].strip()
        if not 1<=len(body)<=100000 or "\x00" in body: raise ValueError("Invalid body")
        return key,unit,title,url,body
    if domain!="external_event": raise ValueError("Unknown domain")
    stamp=datetime.fromisoformat(row["observed_at"])
    if stamp.tzinfo is None or stamp.utcoffset() is None: raise ValueError("Timezone required")
    if row["severity"] not in ("1","2","3","4","5"): raise ValueError("Invalid severity")
    return key,unit,stamp,title,url,number(row["latitude"],-90,90),number(row["longitude"],-180,180),int(row["severity"]),number(row["probability"],0,1),money(row["exposure_qar"])
def chunks(body,size=1000,overlap=100):
    if not 0<=overlap<size: raise ValueError("Invalid chunk parameters")
    return [body[i:i+size] for i in range(0,len(body),size-overlap) if i==0 or i+overlap<len(body)]
