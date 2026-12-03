"""Strict versioned CSV contract for revenue observations; no database dependency."""
import csv
import io
import re
from datetime import date
from decimal import Decimal

FIELDS=("external_key","unit_code","day","actual_qar","forecast_qar")
MAX_BYTES=10*1024*1024
MAX_ROWS=100000

def parse(raw):
    if len(raw)>MAX_BYTES: raise ValueError("File exceeds 10 MiB")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames!=list(FIELDS): raise ValueError("Unexpected CSV header")
    rows=[]
    for i,row in enumerate(reader,1):
        if i>MAX_ROWS: raise ValueError("Row limit exceeded")
        if None in row or any(v is None for v in row.values()): raise ValueError("Malformed CSV row")
        rows.append(row)
    if not rows: raise ValueError("Empty dataset")
    return rows

def validate(row):
    key=row["external_key"].strip()
    unit=row["unit_code"].strip()
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",key): raise ValueError("Invalid external key")
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}",unit): raise ValueError("Invalid unit code")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",row["day"]): raise ValueError("Invalid date")
    day=date.fromisoformat(row["day"])
    amounts=[]
    for f in ("actual_qar","forecast_qar"):
        v=row[f]
        if not re.fullmatch(r"\d{1,16}(\.\d{1,2})?",v): raise ValueError("Invalid "+f)
        amounts.append(Decimal(v))
    return key,unit,day,*amounts
