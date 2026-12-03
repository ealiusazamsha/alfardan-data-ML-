# Automotive relational preview
Synthetic only, local loopback. Separate API on 8002; original pilot stays on 8000. From repository root, back up existing DB before upgrading image/migrations. Run PowerShell:
```powershell
docker compose -f database/compose.yaml up -d --wait
python -m pip install -r enterprise/requirements.txt
$env:DATABASE_URL="postgresql://enterprise_dev:local_schema_only@127.0.0.1:5434/alfardan_enterprise"
python -m enterprise.seed_automotive
python -m uvicorn enterprise.api:app --host 127.0.0.1 --port 8002
```
Open http://localhost:8002/docs and run frontend per frontend/README.md. Fixture is transactional and deterministic: 720 leads, 576 first sales, 36 months; service, parts and warranty records are linked. It is a new dataset, not the original S06 regression numbers. No data deleted. If the reserved synthetic unit already exists the seed skips it; use a disposable database for regeneration/testing. API uses read-only transactions and fixed synthetic scope, but the development connection is privileged; no production authentication or tenant isolation claim. Run python -m pytest enterprise/test_automotive.py -v against a disposable database only. This test persists the fixture. No anomaly ML, full customer feedback dashboard, raw-file ingestion, or real business data in this increment. Dates and thresholds are provisional. Build and PostgreSQL execution pending.
