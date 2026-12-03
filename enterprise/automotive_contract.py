"""Strict synthetic automotive observation contracts."""
import csv,io,re
from datetime import date
from decimal import Decimal
from enterprise.revenue_contract import MAX_BYTES,MAX_ROWS
BASE=("external_key","unit_code","location_code","day")
HEADERS={
 "stock_movement":BASE+("part_key","quantity_delta"),
 "service_completed":BASE+("service_key","revenue_qar"),
 "warranty_claim":BASE+("claim_key","amount_qar"),
 "purchase_line":BASE+("part_key","supplier_key","quantity","unit_cost_qar"),
}
def parse(raw,domain):
    if domain not in HEADERS: raise ValueError("Unknown domain")
    if len(raw)>MAX_BYTES: raise ValueError("File too large")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames!=list(HEADERS[domain]): raise ValueError("Unexpected CSV header")
    rows=[]
    for i,row in enumerate(reader,1):
        if i>MAX_ROWS or None in row or any(v is None for v in row.values()): raise ValueError("Malformed CSV or row limit")
        rows.append(row)
    if not rows: raise ValueError("Empty dataset")
    return rows
def ident(v):
    v=v.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",v): raise ValueError("Invalid identifier")
    return v
def money(v):
    if not re.fullmatch(r"\d{1,16}(\.\d{1,2})?",v): raise ValueError("Invalid amount")
    return Decimal(v)
def validate(row,domain):
    if domain not in HEADERS: raise ValueError("Unknown domain")
    key,unit,loc=(ident(row[k]) for k in BASE[:3])
    if not unit.startswith("SYNTH-"): raise ValueError("Synthetic unit required")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",row["day"]): raise ValueError("Invalid date")
    day=date.fromisoformat(row["day"])
    subject=ident(row[HEADERS[domain][4]])
    if not subject.startswith("SYNTH-"): raise ValueError("Synthetic subject required")
    supplier=None
    qty=1
    amount=Decimal(0)
    if domain=="stock_movement":
        if not re.fullmatch(r"-?\d{1,9}",row["quantity_delta"]): raise ValueError("Invalid movement")
        qty=int(row["quantity_delta"])
        if qty==0: raise ValueError("Zero movement")
    elif domain=="purchase_line":
        supplier=ident(row["supplier_key"])
        if not supplier.startswith("SYNTH-"): raise ValueError("Synthetic supplier required")
        if not re.fullmatch(r"\d{1,9}",row["quantity"]): raise ValueError("Invalid quantity")
        qty=int(row["quantity"])
        if qty==0: raise ValueError("Zero purchase quantity")
        amount=qty*money(row["unit_cost_qar"])
        if amount>Decimal("9999999999999999.99"): raise ValueError("Purchase amount exceeds precision")
    else:
        amount=money(row["revenue_qar" if domain=="service_completed" else "amount_qar"])
    return key,unit,loc,day,subject,supplier,qty,amount
