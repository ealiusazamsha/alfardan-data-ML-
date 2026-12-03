"""Versioned operational CSV adapters; standard library only."""
import csv,io,re
from datetime import date
from decimal import Decimal
from enterprise.revenue_contract import MAX_BYTES,MAX_ROWS
HEADERS={
 "vehicle_sales":("external_key","unit_code","location_code","day","revenue_qar"),
 "room_occupancy":("external_key","unit_code","location_code","day","occupied_nights","available_nights","revenue_qar")
}
def parse(raw,domain):
    if domain not in HEADERS: raise ValueError("Unknown domain")
    if len(raw)>MAX_BYTES: raise ValueError("File too large")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames!=list(HEADERS[domain]): raise ValueError("Unexpected CSV header")
    rows=[]
    for i,row in enumerate(reader,1):
        if i>MAX_ROWS or None in row or any(v is None for v in row.values()): raise ValueError("Invalid CSV structure or row limit")
        rows.append(row)
    if not rows: raise ValueError("Empty dataset")
    return rows
def validate(row,domain):
    if domain not in HEADERS: raise ValueError("Unknown domain")
    keys=[row[k].strip() for k in ("external_key","unit_code","location_code")]
    if any(not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",k) for k in keys): raise ValueError("Invalid identifier")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",row["day"]): raise ValueError("Invalid date")
    day=date.fromisoformat(row["day"])
    if not re.fullmatch(r"\d{1,16}(\.\d{1,2})?",row["revenue_qar"]): raise ValueError("Invalid revenue")
    revenue=Decimal(row["revenue_qar"])
    units,capacity=1,None
    if domain=="room_occupancy":
        nums=[row[k] for k in ("occupied_nights","available_nights")]
        if any(not re.fullmatch(r"\d{1,9}",v) for v in nums): raise ValueError("Invalid room counts")
        units,capacity=map(int,nums)
        if units>capacity or (units==0 and revenue!=0): raise ValueError("Inconsistent room nights")
    return (*keys,day,units,capacity,revenue)
