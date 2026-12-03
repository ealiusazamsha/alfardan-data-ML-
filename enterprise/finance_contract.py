"""Synthetic general-ledger CSV contract: validate complete journals, not individual postings."""
import csv,io,re
from datetime import date
from decimal import Decimal
from collections import defaultdict
from enterprise.revenue_contract import MAX_BYTES,MAX_ROWS
HEADER=("journal_key","line_key","unit_code","posted_on","account_code","debit_qar","credit_qar")
def parse(raw):
    if len(raw)>MAX_BYTES: raise ValueError("File too large")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames!=list(HEADER): raise ValueError("Unexpected header")
    groups=defaultdict(list)
    for i,row in enumerate(reader,1):
        if i>MAX_ROWS or None in row or any(v is None for v in row.values()): raise ValueError("Malformed CSV or row limit")
        groups[row["journal_key"].strip()].append((i,row))
    if not groups: raise ValueError("Empty dataset")
    return groups
def validate_group(group):
    lines=[]
    seen=set()
    for i,row in group:
        keys=[row[k].strip() for k in ("journal_key","line_key","unit_code","account_code")]
        if any(not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",k) for k in keys): raise ValueError("Invalid identifier")
        journal,line,unit,account=keys
        if not unit.startswith("SYNTH-") or not account.startswith("SYNTH-"): raise ValueError("Synthetic master data required")
        if line in seen: raise ValueError("Duplicate line key")
        seen.add(line)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",row["posted_on"]): raise ValueError("Invalid date")
        day=date.fromisoformat(row["posted_on"])
        amounts=[]
        for k in ("debit_qar","credit_qar"):
            if not re.fullmatch(r"\d{1,16}(\.\d{1,2})?",row[k]): raise ValueError("Invalid amount")
            amounts.append(Decimal(row[k]))
        debit,credit=amounts
        if (debit>0)==(credit>0): raise ValueError("Exactly one debit or credit required")
        lines.append((i,journal,line,unit,day,account,debit,credit))
    if len(lines)<2 or len({(x[1],x[3],x[4]) for x in lines})!=1: raise ValueError("Inconsistent journal identity or fewer than two lines")
    if sum(x[6]-x[7] for x in lines)!=0: raise ValueError("Unbalanced journal")
    return lines
