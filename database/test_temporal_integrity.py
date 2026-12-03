"""Regression tests for migration 004; disposable transaction fixtures."""
import uuid
import psycopg
from database.test_integrity import db, add, rejected, unit, customer, location

def test_room_night_dates(db):
    l=location(db,unit(db))
    p=add(db,"INSERT INTO hospitality.property(location_id,name) VALUES (%s,'test')",(l,))
    t=add(db,"INSERT INTO hospitality.room_type(property_id,name) VALUES (%s,'test')",(p,))
    room=add(db,"INSERT INTO hospitality.room(type_id,code) VALUES (%s,'101')",(t,))
    r=add(db,"INSERT INTO hospitality.reservation(customer_id,room_id,arrival,departure,status) VALUES (%s,%s,'2026-01-01','2026-01-03','confirmed')",(customer(db),room))
    q="INSERT INTO hospitality.room_night(room_id,day,reservation_id,available,occupied,revenue) VALUES (%s,%s,%s,true,true,100)"
    db.execute(q,(room,'2026-01-02',r))
    rejected(db,q,(room,'2026-01-03',r))
    rejected(db,"UPDATE hospitality.reservation SET departure='2026-01-02' WHERE id=%s",(r,))
    rejected(db,"UPDATE hospitality.room_night SET day='2025-12-31' WHERE reservation_id=%s",(r,))

def test_first_sale_allocation(db):
    l=location(db,unit(db))
    c=customer(db)
    p=add(db,"INSERT INTO core.product(sku,name,category) VALUES (%s,'test','vehicle')",(uuid.uuid4().hex,))
    m=add(db,"INSERT INTO automotive.vehicle_model(product_id,brand,model) VALUES (%s,'test','test')",(p,))
    v=add(db,"INSERT INTO automotive.vehicle(model_id,vin,location_id,received_on,status) VALUES (%s,%s,%s,'2026-01-01','stock')",(m,uuid.uuid4().hex,l))
    q="INSERT INTO automotive.sale_order(customer_id,location_id,ordered_on,status) VALUES (%s,%s,'2026-01-02','pending')"
    a,b=add(db,q,(c,l)),add(db,q,(c,l))
    line="INSERT INTO automotive.sale_line(order_id,vehicle_id,price,discount,cost) VALUES (%s,%s,100,0,50)"
    db.execute(line,(a,v))
    rejected(db,line,(b,v),psycopg.errors.UniqueViolation)
