"""Source-scoped synthetic analytics. No unrestricted SQL or cross-feed totals."""
from datetime import date
from decimal import Decimal
from collections import defaultdict

# All statements are static. Dataset, unit and date are bound parameters.
MONTHLY_SQL="""SELECT date_trunc('month',day::timestamp)::date,
 count(*) AS sales_count,sum(revenue_qar) AS revenue_qar
 FROM engineering.operational_observation
 WHERE dataset_id=%s AND unit_id=%s AND domain='vehicle_sales'
 AND day>=%s AND day<%s GROUP BY 1 ORDER BY 1"""

def sales_monthly(conn,dataset_id,unit_id,start,end):
    """Return actual accepted observations for one explicitly selected feed."""
    if not start<end or (end-start).days>3660:
        raise ValueError("Invalid date range")
    scope=conn.execute("""SELECT 1 FROM engineering.dataset d
 JOIN core.business_unit u ON u.id=%s
 WHERE d.id=%s AND d.classification='synthetic'
 AND d.name='vehicle_sales_curated_v1' AND u.code LIKE 'SYNTH-%%'""",(unit_id,dataset_id)).fetchone()
    if not scope: raise ValueError("Invalid synthetic scope")
    rows=conn.execute(MONTHLY_SQL,(dataset_id,unit_id,start,end)).fetchall()
    # Decimal values remain strings in transport to avoid binary float rounding.
    return {"classification":"synthetic","dataset_id":dataset_id,"unit_id":unit_id,
            "rows":[{"month":str(m),"sales_count":n,"revenue_qar":str(v)} for m,n,v in rows],
            "total_sales":sum(r[1] for r in rows),
            "total_revenue_qar":str(sum((r[2] for r in rows),Decimal(0))),
            "grain":"accepted source sales observations; not authoritative ledger revenue"}

def scope_list(conn):
    """Only show synthetic datasets that have accepted vehicle sales."""
    rows=conn.execute("""SELECT DISTINCT d.id,u.id,s.name,u.code
 FROM engineering.operational_observation o JOIN engineering.dataset d ON d.id=o.dataset_id
 JOIN engineering.source s ON s.id=d.source_id JOIN core.business_unit u ON u.id=o.unit_id
 WHERE o.domain='vehicle_sales' AND d.classification='synthetic' AND u.code LIKE 'SYNTH-%'
 ORDER BY 1,2 LIMIT 200""").fetchall()
    return [{"dataset_id":d,"unit_id":u,"source":s,"unit_code":c} for d,u,s,c in rows]
