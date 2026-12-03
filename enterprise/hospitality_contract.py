"""Synthetic hospitality source contracts."""
import csv,io,re
from datetime import date
from decimal import Decimal
from enterprise.revenue_contract import MAX_BYTES,MAX_ROWS
from enterprise.automotive_contract import ident,money,BASE
HEADERS={
 "reservation_completed":BASE+("reservation_key","departure","revenue_qar"),
 "food_sale_line":BASE+("product_key","quantity","unit_price_qar","unit_cost_qar"),
 "maintenance_completed":BASE+("asset_key","cost_qar"),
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
def day_value(v):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",v): raise ValueError("Invalid date")
    return date.fromisoformat(v)
def validate(row,domain):
    if domain not in HEADERS: raise ValueError("Unknown domain")
    key,unit,loc=(ident(row[k]) for k in BASE[:3])
    subject=ident(row[HEADERS[domain][4]])
    if not unit.startswith("SYNTH-") or not subject.startswith("SYNTH-"): raise ValueError("Synthetic master data required")
    day=day_value(row["day"])
    qty=1
    end=None
    amount=cost=Decimal(0)
    if domain=="reservation_completed":
        end=day_value(row["departure"])
        qty=(end-day).days
        if not 1<=qty<=366: raise ValueError("Invalid stay duration")
        amount=money(row["revenue_qar"])
    elif domain=="food_sale_line":
        if not re.fullmatch(r"\d{1,9}",row["quantity"]): raise ValueError("Invalid quantity")
        qty=int(row["quantity"])
        if qty==0: raise ValueError("Zero quantity")
        amount=qty*money(row["unit_price_qar"])
        cost=qty*money(row["unit_cost_qar"])
    else:
        cost=money(row["cost_qar"])
    if max(amount,cost)>Decimal("9999999999999999.99"): raise ValueError("Amount exceeds precision")
    return key,unit,loc,day,subject,qty,amount,cost,end
