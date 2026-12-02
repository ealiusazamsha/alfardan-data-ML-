# Delivery plan

1. Recover original assets, inventory the 40 UI references and canonical SQL/PlantUML; identify gaps.
2. Package reproducible synthetic generator and Bronze/Silver/Gold pipeline; keep golden outputs separate; test reconciliation and quarantine.
3. Implement PostgreSQL migrations, ingestion manifests and idempotent loads. Test clean install and rollback.
4. Implement FastAPI read-only KPI and data quality endpoints; document OpenAPI.
5. Implement React UI with actual API data; trace each screen to endpoint, metric and role.
6. Add leakage-safe ML training, model registry and monitoring; then grounded AI query tools.
7. Validate Docker startup, CI, authorization, data lineage and end-to-end workflows.
8. Configure dedicated Supabase staging only after project selection and security review.

Do not mark phases complete until tests run. The initial README commit and these planning documents are not a runnable implementation.
