# Database validation gate
Migration 003 adds composite foreign keys, booking overlap exclusion, journal posting controls, and selected governance constraints. Tests use disposable transaction-scoped fixtures, not the future enterprise synthetic dataset. Existing pilot is untouched.

Run on Windows after the commands in README:
```powershell
python -m database.migrate
python -m pytest database/test_schema.py database/test_integrity.py database/test_temporal_integrity.py database/test_inventory_security.py -q
```
GitHub Actions also provisions PostgreSQL 17 and runs the tests on each push. Do not treat the schema as validated until the actual test run passes.

## Decisions and limits
- Bookings use half-open date ranges; pending/cancelled/no-show bookings do not reserve capacity. Confirm with business stakeholders.
- Posted journals are immutable; corrections require new reversal entries. The application-level posting workflow, privilege separation and concurrency stress tests remain outstanding. Triggers do not protect against privileged DDL or TRUNCATE. Use normal READ COMMITTED transactions for the current posting workflow; stronger isolation requires dedicated concurrency validation.
- Composite keys enforce selected identity links, not every temporal or cross-domain constraint.
- Room-night date containment, vehicle availability, stock overselling, authorization/RLS, audit immutability and vector storage are still pending.
- No bulk seed data, React, or ML changes in this increment.

## Migration 004 (pending runtime validation)
Adds first-sale uniqueness (including cancelled orders; resale/reallocation requires a separately approved lifecycle), room-night date containment and reverse reservation-date checks, consistent quality counts and paired prediction bounds. Existing violations abort migration rather than silently mutate data. The two added tests cover room-night boundaries and first-sale uniqueness. Concurrency, role security, audit protection, stock movements and pgvector remain outstanding. Hosted CI failures have no usable logs; local validation is the fallback, with no paid services required.

## Migration 005 (pending runtime validation)
Adds one domain table (78 total), transactionally maintained current stock balances with nonnegative checks, append-only stock movements and audit events, and read-only scoped access on nine relations. Negative existing balances fail migration. Corrections are compensating movements; chronological stock availability and historical backdating are not enforced. Role provisioning requires a PostgreSQL administrator and actual login names mapped to governance.principal.subject, with unit_data/read permission via assignment. The reader receives no write access or analytics view grants. This is a partial RLS foundation, not complete domain authorization; owner/admin bypass, role inheritance, audit event authenticity, finance concurrency, broader policies and pgvector remain to be addressed. Tests require a disposable local PostgreSQL superuser for SET SESSION AUTHORIZATION and role creation. Hosted CI is optional; use the local runner without purchasing services.

## Migration 006 (pending runtime validation)
Four new tables (82 total): dataset_version, training_dataset, embedding_model, embedding. PostgreSQL 17 container changes to pgvector/pgvector:pg17 (same major version, existing volume retained; back up first). Uses a provisional 384-dimensional embedding contract, cosine HNSW index, and approved-document RLS. Model weights and inference are not included; select a licensed model with matching dimensions before ingestion. Embeddings in tests are mathematical fixtures, not trained outputs. Expanded read-only policies cover fifteen additional domain relations plus embeddings; global catalogs, writes, application authentication, full audit authenticity and concurrency stress tests remain pending. Never expose owner-context analytics views to scoped readers. Dataset hashes are metadata; file verification and leakage-safe split enforcement belong to later pipelines. No paid dependencies.

## Migration 007 (pending runtime validation)
Journal lines require draft status; parent row versions serialize writes; journal truncation is blocked. Three caller-context analytics views expose only existing scoped relations. Dataset versions cannot be reused across split labels within one model (does not detect overlapping content across separate versions). Reader audit API binds actor to session_user; submitted event assertions remain untrusted and do not replace server-side audit. Three rollback-based tests plus one explicit concurrency test added. Run the latter only on a disposable database: python -m pytest database/concurrency_checks.py -v. It commits unique synthetic stock fixtures by design. Hosted CI optional. The new finance locking behavior needs actual two-session verification; production authentication, write grants, full authorization and backup/restore validation remain pending.
