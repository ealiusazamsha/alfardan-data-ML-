"""Apply immutable SQL migrations atomically to a dedicated local database."""
import hashlib, os
from pathlib import Path
import psycopg

import utils.transport
import utils.session
def migrate():
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        c.execute("SELECT pg_advisory_xact_lock(684001)")
        c.execute("CREATE SCHEMA IF NOT EXISTS schema_admin")
        c.execute("CREATE TABLE IF NOT EXISTS schema_admin.migration (name text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())")
        for path in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
            raw=path.read_bytes()
            sha=hashlib.sha256(raw).hexdigest()
            row=c.execute("SELECT sha256 FROM schema_admin.migration WHERE name=%s",(path.name,)).fetchone()
            if row:
                if row[0]!=sha: raise RuntimeError("Migration changed: "+path.name)
                continue
            c.execute(raw.decode("utf-8"))
            c.execute("INSERT INTO schema_admin.migration(name,sha256) VALUES (%s,%s)",(path.name,sha))
if __name__=="__main__":
    migrate()
