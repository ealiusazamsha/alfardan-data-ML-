import os
import psycopg
from fastapi.testclient import TestClient
from enterprise.api import app
from enterprise.seed_automotive import seed,CODE
from database.migrate import migrate

def test_automotive_fixture_and_endpoints():
    # Explicit opt-in against disposable synthetic DB; fixture persists.
    migrate()
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        seed(c)
        assert seed(c) is False
    client=TestClient(app)
    data={}
    for i in range(5,11):
        key=f"S{i:02}"
        response=client.get("/api/enterprise/automotive/"+key)
        assert response.status_code==200,response.text
        data[key]=response.json()["rows"]
        assert data[key]
    assert len(data["S06"])==36
    assert sum(r["orders"] for r in data["S05"])==576
    assert len(data["S10"])==720
    assert sum(float(r["revenue_qar"]) for r in data["S05"])==sum(float(r["revenue_qar"]) for r in data["S06"])
    assert all(r["on_hand"]>=0 for r in data["S08"])
    assert client.get("/api/enterprise/automotive/S01").status_code==404
