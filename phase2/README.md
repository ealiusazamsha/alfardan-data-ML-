# Phase 2A — PostgreSQL regression bridge
Local synthetic data only. No Supabase Cloud or external AI APIs. Original pilot remains unchanged. This is a scoped pilot schema, not the full 68-table enterprise design. Python validation and training still use temporary files; PostgreSQL independently aggregates Silver sales and serves the API. Model retraining from SQL, role separation, migration history, React, and RAG are later work.

## Windows PowerShell (repository root)
```powershell
docker compose -f phase2/compose.yaml up -d --wait
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r phase2/requirements.txt
$env:DATABASE_URL="postgresql://pilot:local_pilot_only@127.0.0.1:5433/alfardan"
python -m phase2.store
python -m pytest pilot/test_pipeline.py phase2/test_store.py -q
python -m uvicorn phase2.api:app --host 127.0.0.1 --port 8000
```
Stop the previous API before launching this one. Open http://127.0.0.1:8000/automotive/sales-intelligence and /docs. The local development password is public and must never be used outside this synthetic loopback environment.

```mermaid
flowchart LR
 A[Deterministic pilot CSV] --> B[Bronze raw bytes and rows]
 B --> C[Python validation]
 C --> D[Silver typed sales]
 C --> Q[Quarantine]
 D --> E[Gold SQL monthly view]
 C --> M[Local ML-01]
 M --> F[Gold model artifact]
 E --> G[FastAPI]
 F --> G
 G --> H[S06 HTML]
```
Acceptance: 722 source rows, 720 accepted, one duplicate, one quarantine, 36 months, QAR 86,350,592 total, QAR 2,850,834 forecast. Repeated loading must not duplicate rows. Integration tests require a running local PostgreSQL database. No production or real-data readiness claimed.
