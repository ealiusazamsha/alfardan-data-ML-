# Alfardan engineering operating contract

## Mission and source of truth
Deliver all 40 screens across the nine functional modules as a local-first, database-backed intelligence platform. Read README, docs/, database/README.md, database/VALIDATION.md and the screen registry before changing code. Inspect the original reconciliation archive locally if available; do not invent missing UI or business rules. Record conflicts and assumptions. Do not commit confidential client assets, credentials or real data to this public repository.

## Working rules
- Inspect git status, current SHA, remote and existing tests before editing. Preserve uncommitted user changes. Use a focused branch and reviewable commits; no force push, destructive reset, database volume deletion or production deployment without explicit approval.
- Preserve the separate working pilot and its API. PostgreSQL 17 enterprise development currently binds loopback port 5434; pilot API uses 8000. Diagnose occupied ports before changing them; do not kill unknown processes.
- Use additive numbered migrations; never rewrite an applied migration. Verify clean install, upgrade, repeat invocation, and backup/restore. Keep schema inventory and screen mapping current.
- Use isolated dependencies and pinned versions. Prefer Python/FastAPI, React/TypeScript, Docker Compose and local ML/LLM infrastructure. No mandatory paid inference API. Check hardware, model license and resource constraints before selecting models.
- Run actual commands, inspect failures, fix causes, rerun tests. Never claim success from code inspection alone, skip tests to obtain green status, or fake data/API responses. Label synthetic data and provisional business rules.
- Keep secrets outside Git; use least privilege, parameterized SQL, validated input, scoped authorization, and safe logging. Do not weaken host security or sandbox controls. Request approval for privileged installs or external writes when required.

## Baseline and regression contract
The user reported five database tests passed locally in 0.69 seconds after migration 003; Git pull failed because Git was unavailable in PowerShell, so exact local SHA remains unverified. The S06 pilot PDF shows 720 accepted records, one quarantined, one duplicate, 36 months, QAR 86,350,592 total, QAR 2,850,834 December 2026 forecast, and held-out MAE QAR 89,493.667. Preserve these fixed-fixture regression values; larger datasets must be separate. Forecast performance on synthetic data is not evidence of real-world accuracy.

## Delivery order and gates
1. Bootstrap: verify Git/PATH, Python, Docker, Node as needed; preserve existing ZIP checkout and data. Clone into a separate directory if not a repository. Record exact SHA. Run scripts/validate-database.ps1 and capture output.
2. Phase 2C: review all 77 domain tables across ten schemas and five analytical views against the registry. Harden inventory/vehicle allocation, room-night dates, cross-entity references, financial posting concurrency, least-privilege roles, business-unit isolation/RLS, audit protection, and pgvector with embedding metadata. Add positive, negative, two-session concurrency, non-owner authorization, and migration tests. Verify all paths on real PostgreSQL; document unresolved stakeholder decisions.
3. Data: deterministic, referentially consistent synthetic datasets across all modules; configurable volume; Bronze raw, Silver validated, Gold reconciled; quarantine, deduplication, lineage, repeatable ingestion, reconciliation and quality metrics.
4. Backend: typed versioned FastAPI contracts, authentication and authorization, filters, pagination, aggregate/drill-down consistency, health/readiness, OpenAPI and integration tests.
5. Frontend: start with six automotive screens, S06 first, then remaining screens. Match original approved designs; reusable responsive React components, real API charts, filters, drill-downs, export, loading/error/empty states, accessibility and browser tests. No fabricated KPI values.
6. ML: time-aware train/validation/test splits, baseline comparison, leakage checks, prediction intervals, dataset/model versions, local artifact registry and monitoring. Keep inference reproducible.
7. Local AI: choose hardware-compatible licensed models and embeddings; retrieval respects authorization; grounded citations, abstention, prompt-injection and cross-unit leakage tests. No unrestricted SQL execution.
8. Release: integrated Compose startup, persistent data, health checks, CI, dependency/security checks, backup/restore, screen-by-screen acceptance and documented deployment. Production readiness requires stakeholder approval and operational/security review.

## Definition of done
Each change has requirement-to-code-to-test traceability, passing relevant tests with actual logs, updated docs, explicit limitations, and a reviewable commit. Maintain a 40-screen matrix with status, data source, KPI definition, endpoint, UI route, access policy and test evidence. Do not mark a screen complete until its real database-to-UI path passes. If blocked, record exact error and continue independent work. Report implemented versus runtime-verified versus pending. Update progress at each checkpoint; resume from the last verified gate rather than restarting.
