"""Regression tests for 007, including a two-connection stock race."""
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
import psycopg
from database.test_integrity import db,add,rejected,unit,location,migrate

def test_stock_concurrency():
    # Use a disposable database. Committed fixtures intentionally remain in the
    # append-only ledger; unique keys make repeated executions independent.
    migrate()
    url=os.environ["DATABASE_URL"]
    with psycopg.connect(url) as c:
        loc=location(c,unit(c))
        p=add(c,"INSERT INTO core.product(sku,name,category) VALUES (%s,'concurrency fixture','part')",(uuid.uuid4().hex,))
        part=add(c,"INSERT INTO automotive.part(product_id,reorder_level) VALUES (%s,0)",(p,))
        q="INSERT INTO automotive.part_movement(part_id,location_id,occurred_at,quantity_delta) VALUES (%s,%s,now(),%s)"
        c.execute(q,(part,loc,10))
    def consume():
        try:
            with psycopg.connect(url) as c:
                c.execute("SET LOCAL lock_timeout='10s'")
                c.execute(q,(part,loc,-7))
            return True
        except psycopg.errors.CheckViolation:
            return False
    from threading import Barrier
    barrier=Barrier(2,timeout=10)
    def simultaneous():
        barrier.wait()
        return consume()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _: simultaneous(),range(2)))
    assert sorted(results)==[False,True]
    with psycopg.connect(url) as c:
        assert c.execute("SELECT on_hand FROM automotive.part_balance WHERE part_id=%s AND location_id=%s",(part,loc)).fetchone()[0]==3
