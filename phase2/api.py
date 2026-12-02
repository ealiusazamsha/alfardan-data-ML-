from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pathlib import Path
from phase2.store import connect

app=FastAPI(title="Alfardan PostgreSQL pilot")
@app.get("/api/v1/automotive/sales")
def sales():
    with connect() as c:
        return [{"period":p,"revenue_qar":v} for p,v in c.execute("SELECT period,revenue_qar FROM gold.monthly JOIN gold.active USING(sha) ORDER BY period")]
@app.get("/api/v1/automotive/forecast")
def forecast():
    with connect() as c:
        return c.execute("SELECT artifact FROM gold.model JOIN gold.active USING(sha)").fetchone()[0]
@app.get("/api/v1/automotive/quality")
def quality():
    with connect() as c:
        return c.execute("SELECT summary FROM bronze.batch JOIN gold.active USING(sha)").fetchone()[0]
@app.get("/automotive/sales-intelligence",response_class=HTMLResponse)
def screen():
    return (Path(__file__).resolve().parents[1]/"pilot/screen.html").read_text(encoding="utf-8")
