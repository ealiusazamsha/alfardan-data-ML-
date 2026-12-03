"""Public market analytics over a single immutable source snapshot."""
from collections import defaultdict
from decimal import Decimal,InvalidOperation
import re
def profile(rows):
    """Discover numeric and categorical fields without assuming source semantics."""
    keys=sorted({k for row in rows for k in row})
    out=[]
    for key in keys:
        vals=[r[key] for r in rows if r.get(key) is not None and r.get(key)!=""]
        numeric=sum(type(v) in (int,float) for v in vals)
        out.append({"field":key,"present":len(vals),"numeric":numeric,"sample":str(vals[0])[:120] if vals else None})
    return out
def aggregate(rows,group,metric,operation,filter_field=None,filter_value=None):
    """Explicit grouping/metric selection. Do not sum rates or overlapping totals automatically."""
    fields={k for r in rows for k in r}
    if group not in fields or (operation!="count" and metric not in fields) or (filter_field and filter_field not in fields):
        raise ValueError("Unknown field")
    if operation not in ("count","sum","mean"): raise ValueError("Unsupported aggregation")
    buckets=defaultdict(list)
    for row in rows:
        if filter_field and str(row.get(filter_field))!=filter_value: continue
        if row.get(group) is None: continue
        value=1 if operation=="count" else row.get(metric)
        if value is None: continue
        if type(value) not in (int,float): raise ValueError("Non-numeric metric")
        d=Decimal(str(value))
        if not d.is_finite(): raise ValueError("Invalid numeric value")
        buckets[str(row[group])].append(d)
    if len(buckets)>500: raise ValueError("Too many groups; select a narrower filter")
    return [{"label":k,"value":float(sum(v) if operation!="mean" else sum(v)/len(v)),"records":len(v)} for k,v in sorted(buckets.items())]
