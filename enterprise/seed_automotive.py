"""Deterministic, explicitly synthetic automotive fixture; atomic and idempotent."""
import os
import random
from datetime import date,timedelta
import psycopg
from database.migrate import migrate

CODE="SYNTH-AUTO-V1"
def seed(conn):
    rng=random.Random(42)
    def add(q,p=()):
        return conn.execute(q+" RETURNING id",p).fetchone()[0]
    conn.execute("SELECT pg_advisory_xact_lock(684008)")
    if conn.execute("SELECT 1 FROM core.business_unit WHERE code=%s",(CODE,)).fetchone():
        return False
    u=add("INSERT INTO core.business_unit(code,name) VALUES (%s,'Synthetic automotive')",(CODE,))
    locs=[add("INSERT INTO core.location(unit_id,code,name) VALUES (%s,%s,%s)",(u,str(i),name)) for i,name in enumerate(("Demo showroom A","Demo showroom B"))]
    models=[]
    for i in range(4):
        p=add("INSERT INTO core.product(sku,name,category) VALUES (%s,%s,'vehicle')",(f"{CODE}-V{i}",f"Demo model {i+1}"))
        models.append(add("INSERT INTO automotive.vehicle_model(product_id,brand,model) VALUES (%s,'Synthetic',%s)",(p,f"Model {i+1}")))
    supplier=add("INSERT INTO automotive.supplier(code,name) VALUES (%s,'Synthetic supplier')",(CODE,))
    parts=[]
    for i in range(6):
        p=add("INSERT INTO core.product(sku,name,category) VALUES (%s,%s,'part')",(f"{CODE}-P{i}",f"Demo part {i+1}"))
        parts.append(add("INSERT INTO automotive.part(product_id,reorder_level) VALUES (%s,15)",(p,)))
    for loc in locs:
        po=add("INSERT INTO automotive.purchase_order(supplier_id,location_id,ordered_on,expected_on,status) VALUES (%s,%s,'2023-11-01','2023-11-10','received')",(supplier,loc))
        for part in parts:
            conn.execute("INSERT INTO automotive.purchase_line(purchase_id,part_id,quantity,unit_cost) VALUES (%s,%s,150,100)",(po,part))
            conn.execute("INSERT INTO automotive.part_movement(part_id,location_id,occurred_at,quantity_delta) VALUES (%s,%s,'2023-11-10T09:00:00+03',150)",(part,loc))
    for month in range(36):
        start=date(2023+(11+month)//12,(11+month)%12+1,1)
        for i in range(20):
            n=month*20+i
            loc=locs[i%2]
            day=start+timedelta(days=i)
            sold=i<16
            customer=add("INSERT INTO core.customer(external_key,display_name) VALUES (%s,%s)",(f"{CODE}-C{n}",f"Synthetic customer {n+1:04}"))
            lead=add("INSERT INTO automotive.lead(customer_id,location_id,created_at,channel,status) VALUES (%s,%s,%s,%s,%s)",(customer,loc,day,["web","walk-in","referral"][i%3],"won" if sold else "lost"))
            conn.execute("INSERT INTO automotive.lead_event(lead_id,occurred_at,stage) VALUES (%s,%s,%s)",(lead,day,"won" if sold else "lost"))
            if not sold: continue
            vehicle=add("INSERT INTO automotive.vehicle(model_id,vin,location_id,received_on,status) VALUES (%s,%s,%s,%s,'delivered')",(models[i%4],f"DEMO-{n:012}",loc,day-timedelta(days=30)))
            order=add("INSERT INTO automotive.sale_order(lead_id,customer_id,location_id,ordered_on,status) VALUES (%s,%s,%s,%s,'completed')",(lead,customer,loc,day))
            price=85000+month*1100+(i%4)*12000+rng.randint(-3000,3000)
            line=add("INSERT INTO automotive.sale_line(order_id,vehicle_id,price,discount,cost) VALUES (%s,%s,%s,1500,%s)",(order,vehicle,price,round(price*.76)))
            conn.execute("INSERT INTO automotive.delivery(line_id,delivered_on) VALUES (%s,%s)",(line,day))
            warranty=add("INSERT INTO automotive.warranty(vehicle_id,starts_on,ends_on) VALUES (%s,%s,%s)",(vehicle,day,day+timedelta(days=1095)))
            if i%3==0:
                opened=day+timedelta(days=7)
                closed=opened+timedelta(days=1)
                service=add("INSERT INTO automotive.service_order(vehicle_id,customer_id,location_id,opened_at,closed_at,status) VALUES (%s,%s,%s,%s,%s,'closed')",(vehicle,customer,loc,opened,closed))
                conn.execute("INSERT INTO automotive.service_line(service_id,description,labor_hours,amount) VALUES (%s,'Synthetic scheduled service',2,%s)",(service,400+rng.randint(0,200)))
                conn.execute("INSERT INTO automotive.part_movement(part_id,location_id,service_id,occurred_at,quantity_delta) VALUES (%s,%s,%s,%s,-1)",(parts[(month+i)%6],loc,service,opened))
                conn.execute("INSERT INTO automotive.customer_feedback(customer_id,service_id,submitted_at,score) VALUES (%s,%s,%s,%s)",(customer,service,closed,rng.randint(3,5)))
                if i%6==0:
                    conn.execute("INSERT INTO automotive.warranty_claim(warranty_id,service_id,filed_on,amount,status) VALUES (%s,%s,%s,%s,%s)",(warranty,service,closed,500+rng.randint(0,1000),"approved" if month%3 else "pending"))
    return True

if __name__=="__main__":
    migrate()
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        c.execute("SET LOCAL TIME ZONE 'Asia/Qatar'")
        print("Synthetic fixture created" if seed(c) else "Synthetic fixture already exists; unchanged")
