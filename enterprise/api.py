"""Local synthetic-only read API. Separate service; never expose to public networks."""
import os
import logging
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI,HTTPException
from enterprise.seed_automotive import CODE

from enterprise.knowledge_api import router as knowledge_router
app=FastAPI(title="Alfardan enterprise intelligence preview")
app.include_router(knowledge_router)
from enterprise.data_api import router as data_router
app.include_router(data_router)
from enterprise.public_api import router as public_router
app.include_router(public_router)
log=logging.getLogger(__name__)
# All SQL is fixed, scoped to the synthetic business unit, and executed read-only.
Q={
"S05": """SELECT l.name AS location,count(DISTINCT o.id) AS orders,coalesce(sum(s.net_amount),0) AS revenue_qar,coalesce(sum(s.net_amount-s.cost),0) AS margin_qar FROM core.location l LEFT JOIN automotive.sale_order o ON o.location_id=l.id AND o.status='completed' LEFT JOIN automotive.sale_line s ON s.order_id=o.id WHERE l.unit_id=%s GROUP BY l.id ORDER BY l.name""",
"S06": """SELECT month::text AS month,orders,revenue_qar,gross_margin_qar FROM analytics.auto_sales_monthly WHERE unit_id=%s ORDER BY month""",
"S07": """SELECT l.name AS location,s.status,count(DISTINCT s.id) AS service_orders,coalesce(sum(sl.amount),0) AS service_revenue_qar,coalesce(sum(sl.labor_hours),0) AS labor_hours FROM automotive.service_order s JOIN core.location l ON l.id=s.location_id LEFT JOIN automotive.service_line sl ON sl.service_id=s.id WHERE l.unit_id=%s GROUP BY l.name,s.status ORDER BY l.name,s.status""",
"S08": """SELECT l.name AS location,p.sku,p.name AS part,b.on_hand,a.reorder_level,(b.on_hand<=a.reorder_level) AS reorder_required FROM automotive.part_balance b JOIN core.location l ON l.id=b.location_id JOIN automotive.part a ON a.id=b.part_id JOIN core.product p ON p.id=a.product_id WHERE l.unit_id=%s ORDER BY l.name,p.sku""",
"S09": """SELECT l.name AS location,c.status,count(*) AS claims,sum(c.amount) AS claim_amount_qar,max(c.amount) AS largest_claim_qar FROM automotive.warranty_claim c JOIN automotive.warranty w ON w.id=c.warranty_id JOIN automotive.vehicle v ON v.id=w.vehicle_id JOIN core.location l ON l.id=v.location_id WHERE l.unit_id=%s GROUP BY l.name,c.status ORDER BY l.name,c.status""",
"S10": """WITH leads AS (SELECT a.customer_id,count(*) AS leads,count(*) FILTER(WHERE a.status='won') AS won FROM automotive.lead a JOIN core.location l ON l.id=a.location_id WHERE l.unit_id=%s GROUP BY a.customer_id), orders AS (SELECT o.customer_id,count(DISTINCT o.id) AS orders,sum(s.net_amount) AS revenue_qar FROM automotive.sale_order o JOIN core.location l ON l.id=o.location_id JOIN automotive.sale_line s ON s.order_id=o.id WHERE l.unit_id=%s AND o.status='completed' GROUP BY o.customer_id), services AS (SELECT s.customer_id,count(*) AS service_orders FROM automotive.service_order s JOIN core.location l ON l.id=s.location_id WHERE l.unit_id=%s GROUP BY s.customer_id) SELECT c.external_key AS customer_key,c.display_name,leads.leads,leads.won,coalesce(orders.orders,0) AS orders,coalesce(orders.revenue_qar,0) AS revenue_qar,coalesce(services.service_orders,0) AS service_orders FROM leads JOIN core.customer c ON c.id=leads.customer_id LEFT JOIN orders ON orders.customer_id=c.id LEFT JOIN services ON services.customer_id=c.id WHERE c.external_key LIKE 'SYNTH-AUTO-V1-C%%' ORDER BY c.external_key"""
}
@app.get("/api/enterprise/health")
def health():
    return {"status":"ok","service":"enterprise-automotive","data":"synthetic"}

@app.get("/api/enterprise/automotive/{screen_id}")
def screen(screen_id:str):
    if screen_id not in Q: raise HTTPException(404,"Unknown automotive screen")
    url=os.environ.get("DATABASE_URL")
    if not url: raise HTTPException(503,"DATABASE_URL not configured")
    try:
        with psycopg.connect(url,row_factory=dict_row,connect_timeout=5) as c:
            c.execute("SET TRANSACTION READ ONLY")
            c.execute("SET LOCAL statement_timeout='10s'")
            unit=c.execute("SELECT id FROM core.business_unit WHERE code=%s",(CODE,)).fetchone()
            if not unit: raise HTTPException(503,"Synthetic fixture not initialized")
            rows=c.execute(Q[screen_id],(unit["id"],)*(3 if screen_id=="S10" else 1)).fetchall()
            return {"screen":screen_id,"source":"PostgreSQL synthetic fixture","rows":rows}
    except psycopg.Error:
        log.exception("Database query failed")
        raise HTTPException(503,"Database unavailable or migration incomplete")
