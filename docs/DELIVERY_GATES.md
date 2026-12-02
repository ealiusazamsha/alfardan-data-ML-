# Delivery status and handoff
Baseline: main commit afa7e8933558be4e9ef96b6675da816f18f56b75 (migration 003). User-reported five passing local tests; exact local SHA unverified. Current S06 PDF shows fixed-fixture baseline in AGENTS.md. No full React or enterprise data load verified.

## Local handoff
Open the actual checkout in local Codex. Ask it to read AGENTS.md and this document, check Git/PATH and repository status, preserve local changes and data, and execute scripts/validate-database.ps1. If Git is absent, propose or perform installation only with required host approval (winget install --id Git.Git -e); reopen shell and verify Git. If current folder is a ZIP, clone into a separate directory. Never overwrite the existing checkout or remove Docker volumes.
Run from repository root: powershell -NoProfile -File scripts/validate-database.ps1
If execution policy blocks the script, follow local policy or run its commands individually rather than changing machine-wide policy.
The script installs isolated Python dependencies, starts the existing local database, repeats migrations and runs the current tests. It does not pull automatically, delete data, or install Git. Add .venv-db/ to local Git exclusions if not already ignored; never commit environments.

## Next gate
Phase 2C database hardening must pass concurrency, role isolation, audit, vector and migration tests before enterprise data generation. Existing five tests are only an initial baseline. See AGENTS.md for sequencing. Track each screen against the repository registry and original reference assets; do not claim 40/40 until actual end-to-end evidence exists.
