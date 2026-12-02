# First vertical slice: automotive sales and ML-01
This is an independent local pilot, not the completed 40-screen platform. S06 Sales Intelligence and its proposed route /automotive/sales-intelligence are taken from the supplied V2 DRAFT registry; the screen is a minimal new HTML reference, not a reproduction of the original image.

## Run from repository root
Python 3.12 recommended.
```bash
python -m venv .venv
# Activate the environment for your OS
pip install -r pilot/requirements.txt
python -m pilot.pipeline
python -m pytest pilot/test_pipeline.py -q
python -m uvicorn pilot.api:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/automotive/sales-intelligence or /docs.
No cloud keys required. The runtime is local-only, unauthenticated and synthetic. Do not expose it to the network.

## Data contract
36 months December 2023–November 2026, 20 fictional sales per month including cancellations, plus duplicate and invalid records. Source/Bronze CSV is preserved byte-for-byte within a run; Silver validates transactions, Gold aggregates completed sales. Manifest includes source hash. Runtime outputs are ignored by Git. No actual finance reconciliation, inventory or client data. This is a new fixture, not the earlier 6,996-record set.

## Model
ML-01 compares seasonal naive and fitted linear trend using expanding-window one-step forecasts. First 24 months warmup, next six validation for model selection, last six held-out for evaluation; final refit on all history for December forecast. MAE is QAR; no claims of real-world accuracy. Model metadata and coefficients stored as JSON, not MLflow yet.

## Traceability
S06 -> business.sale / business.sale_line (planned PostgreSQL mapping) -> analytics.financial_fact (planned) -> /api/v1/automotive/sales, /forecast, /quality -> ML-01. Current implementation reads generated Gold CSV/JSON, not PostgreSQL. Full migrations, React integration, original PNG upload, CI execution, authorization, LLM and RAG pending. 
