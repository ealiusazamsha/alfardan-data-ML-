from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pathlib import Path
import csv,json
from pilot.pipeline import ROOT,run

app=FastAPI(title="Alfardan automotive pilot")
@app.on_event("startup")
def startup():
    run()
@app.get("/api/v1/automotive/sales")
def sales():
    with (ROOT/"gold/monthly.csv").open() as f:
        return list(csv.DictReader(f))
@app.get("/api/v1/automotive/forecast")
def forecast():
    return json.loads((ROOT/"gold/model.json").read_text())
@app.get("/api/v1/automotive/quality")
def quality():
    return json.loads((ROOT/"gold/summary.json").read_text())
@app.get("/automotive/sales-intelligence",response_class=HTMLResponse)
def screen():
    return (Path(__file__).parent/"screen.html").read_text()
