# Database validation gate
Migration 003 adds composite foreign keys, booking overlap exclusion, journal posting controls, and selected governance constraints. Tests use disposable transaction-scoped fixtures, not the future enterprise synthetic dataset. Existing pilot is untouched.

Run on Windows after the commands in README:
```powershell
python -m database.migrate
python -m pytest database/test_schema.py database/test_integrity.py database/test_temporal_integrity.py -q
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
