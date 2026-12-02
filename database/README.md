# Enterprise database foundation — draft v1
77 domain tables, 10 domain schemas, five analytical views and a separate migration ledger. This is a new proposed physical schema derived from the supplied draft 40-screen registry, not an exact reconstruction of the previously discussed 68-table design (original DDL not available). No synthetic seed data in this phase. Existing Phase 2A is unchanged.

## Local installation (PowerShell, repository root)
```powershell
docker compose -f database/compose.yaml up -d --wait
pip install -r database/requirements.txt
$env:DATABASE_URL="postgresql://enterprise_dev:local_schema_only@127.0.0.1:5434/alfardan_enterprise"
python -m database.migrate
python -m pytest database/test_schema.py database/test_integrity.py -q
```
Only for loopback synthetic development. No real credentials or customer data. Migration checksums prevent editing applied SQL. New changes require new numbered migrations.

## Architecture
```mermaid
flowchart LR
 A[Source systems] --> B[Engineering raw batches]
 B --> C[Validated core and domain tables]
 C --> D[Analytics SQL views and KPI observations]
 C --> E[ML features and predictions]
 B --> F[Knowledge documents and chunks]
 D --> G[Future FastAPI and React]
 E --> G
 F --> H[Future local RAG]
 H --> G
 I[Governance and audit] -.-> G
```

## Table inventory
- **core (6):** business_unit, location, customer, product, calendar, exchange_rate
- **automotive (17):** vehicle_model, vehicle, lead, lead_event, sale_order, sale_line, delivery, service_order, service_line, part, part_movement, supplier, purchase_order, purchase_line, warranty, warranty_claim, customer_feedback
- **hospitality (11):** property, room_type, room, reservation, room_night, outlet, food_order, food_line, asset, asset_reading, maintenance_order
- **finance (4):** account, journal, journal_line, budget
- **risk (6):** event, impact, mitigation, scenario, simulation, sensitivity
- **governance (8):** principal, role, permission, role_permission, assignment, audit_event, access_request, configuration
- **engineering (9):** source, dataset, ingestion_batch, raw_record, pipeline_run, quality_result, quarantine, lineage_edge, infrastructure_metric
- **ml (7):** model, model_version, feature_definition, feature_value, prediction, monitoring_result, attribution
- **knowledge (2):** document, chunk
- **reporting (7):** kpi_definition, kpi_observation, conversation, message, report, report_schedule, report_run

## Outstanding integrity and security work
Domain tables are canonical targets, but ingestion into them, row-level authorization, separate database roles, immutable audit permissions, complete cross-entity consistency, temporal checks, and knowledge vector indexing are not implemented; migration 003 adds basic posting balance enforcement, selected identity links and reservation overlap protection. Currency values in automotive and hospitality are assumed QAR for the pilot. Operational KPI definitions and accounting recognition rules require stakeholder confirmation. Migration 003 blocks unbalanced posting under the documented workflow. See [validation gate](VALIDATION.md) for limitations. pgvector and model runtime are intentionally deferred. No production deployment. Tests require actual PostgreSQL. 
