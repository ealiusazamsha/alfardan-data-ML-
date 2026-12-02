from fastapi.testclient import TestClient
from phase2.store import load
from phase2.api import app

def test_regression():
    s,m=load()
    assert load()==(s,m)
    assert (s["source_rows"],s["accepted"],s["quarantined"],s["duplicates"],s["months"])==(722,720,1,1,36)
    assert s["revenue_qar"]==86350592
    assert m["forecast_qar"]==2850834
    c=TestClient(app)
    rows=c.get("/api/v1/automotive/sales").json()
    assert len(rows)==36 and sum(r["revenue_qar"] for r in rows)==86350592
    assert c.get("/api/v1/automotive/forecast").json()==m
    assert c.get("/api/v1/automotive/quality").json()==s
    assert "S06 — Sales Intelligence" in c.get("/automotive/sales-intelligence").text
