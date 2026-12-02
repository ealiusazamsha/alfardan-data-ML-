"""Local synthetic pilot bridge. Run explicitly; no startup reseeding."""
import csv, os, tempfile
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
from pilot.pipeline import run

def connect():
    return psycopg.connect(os.environ["DATABASE_URL"])

def load():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        summary, model=run(root)
        sha=summary["sha256"]
        def rows(path):
            with (root/path).open(encoding="utf-8", newline="") as f:
                return list(csv.DictReader(f))
        with connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(42006)")
            conn.execute(Path(__file__).with_name("001.sql").read_text(encoding="utf-8"))
            conn.execute("INSERT INTO bronze.batch VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",(sha,(root/"bronze/sales.csv").read_bytes(),Jsonb(summary)))
            with conn.cursor() as cur:
                cur.executemany("INSERT INTO bronze.sale VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",[(sha,i,Jsonb(r)) for i,r in enumerate(rows("bronze/sales.csv"),1)])
                cur.executemany("INSERT INTO silver.sale(sha,id,sold_on,location,quantity,price,discount,status) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",[(sha,r["id"],r["date"],r["location"],int(r["quantity"]),int(r["price"]),int(r["discount"]),r["status"]) for r in rows("silver/sales.csv")])
                cur.executemany("INSERT INTO silver.quarantine VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",[(sha,i,Jsonb(r)) for i,r in enumerate(rows("quarantine/sales.csv"),1)])
            conn.execute("INSERT INTO gold.model VALUES (%s,%s) ON CONFLICT (sha) DO UPDATE SET artifact=excluded.artifact",(sha,Jsonb(model)))
            monthly=conn.execute("SELECT period,revenue_qar FROM gold.monthly WHERE sha=%s ORDER BY period",(sha,)).fetchall()
            assert monthly==[(r["period"],int(r["revenue_qar"])) for r in rows("gold/monthly.csv")]
            for table,key in [("bronze.sale","source_rows"),("silver.sale","accepted"),("silver.quarantine","quarantined")]:
                assert conn.execute(f"SELECT count(*) FROM {table} WHERE sha=%s",(sha,)).fetchone()[0]==summary[key]
            conn.execute("INSERT INTO gold.active VALUES (true,%s) ON CONFLICT (singleton) DO UPDATE SET sha=excluded.sha",(sha,))
        return summary,model

if __name__=="__main__":
    print(load())
