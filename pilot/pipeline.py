"""Synthetic automotive vertical slice; no external services or APIs."""
from pathlib import Path
from datetime import date
import csv, json, random, hashlib, shutil, statistics

ROOT = Path(__file__).resolve().parents[1] / "data/runtime"

def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def run(root=ROOT):
    root = Path(root)
    rng = random.Random(42)
    raw = []
    for i in range(36):
        year, month = 2023 + (11+i)//12, (11+i)%12+1
        for day in range(1,21):
            amount = 100000 + i*1200 + (month%6)*2500 + rng.randrange(-5000,5001)
            raw.append(dict(id=f"S{i:02d}-{day:02d}", date=f"{year}-{month:02d}-{day:02d}", location="AUTO01", quantity=1, price=amount, discount=1000, status="CANCELLED" if day==20 else "COMPLETED"))
    raw += [dict(raw[0]),dict(id="BAD",date="2026-11-01",location="UNKNOWN",quantity=1,price=100,discount=200,status="COMPLETED")]
    source=root/"source/sales.csv"
    write(source,raw)
    bronze=root/"bronze/sales.csv"
    bronze.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source,bronze)
    manifest={"sha256":hashlib.sha256(bronze.read_bytes()).hexdigest(),"source_rows":len(raw),"seed":42}
    accepted=[]; rejects=[]; seen={}; dup=0
    with bronze.open(newline="",encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key=row["id"]
            if key in seen:
                if seen[key]==row: dup+=1; continue
                raise ValueError("Conflicting transaction ID")
            seen[key]=dict(row)
            try:
                q,p,d=map(int,(row["quantity"],row["price"],row["discount"]))
                date.fromisoformat(row["date"])
                if row["location"]!="AUTO01" or q<=0 or p<0 or not 0<=d<=q*p or row["status"] not in {"COMPLETED","CANCELLED"}:
                    raise ValueError("Invalid sale")
                row["revenue_qar"]=(q*p-d) if row["status"]=="COMPLETED" else 0
                accepted.append(row)
            except ValueError:
                rejects.append(dict(row,reason="Contract validation failed"))
    write(root/"silver/sales.csv",accepted)
    write(root/"quarantine/sales.csv",rejects)
    totals={}
    for row in accepted:
        period=row["date"][:7]
        totals[period]=totals.get(period,0)+row["revenue_qar"]
    gold=[dict(period=k,revenue_qar=v) for k,v in sorted(totals.items())]
    write(root/"gold/monthly.csv",gold)
    assert sum(totals.values())==sum(x["revenue_qar"] for x in accepted)
    assert len(raw)==len(accepted)+len(rejects)+dup
    # Fit an ordinary least squares trend using only the first 24 months.
    # Tune selection on months 25–30, evaluate the selected model on months 31–36.
    y=[x["revenue_qar"] for x in gold]
    def fit(values):
        x=list(range(len(values))); mx=statistics.mean(x); my=statistics.mean(values)
        slope=sum((a-mx)*(b-my) for a,b in zip(x,values))/sum((a-mx)**2 for a in x)
        return my-slope*mx,slope
    def predict(name,history):
        if name=="seasonal_naive": return history[-12]
        a,b=fit(history)
        return round(a+b*len(history))
    def errors(name,start,end):
        return [abs(y[i]-predict(name,y[:i])) for i in range(start,end)]
    names=["seasonal_naive","linear_trend"]
    validation={n:statistics.mean(errors(n,24,30)) for n in names}
    selected=min(names,key=validation.get)
    test={n:statistics.mean(errors(n,30,36)) for n in names}
    intercept,slope=fit(y)
    artifact={"selected":selected,"training_policy":"expanding window; one-step-ahead","validation_mae_qar":validation,"test_mae_qar":test,"next_period":"2026-12","forecast_qar":predict(selected,y),"final_fit":{"intercept":intercept,"slope":slope,"seasonal_lag_value":y[-12]},"source_sha256":manifest["sha256"]}
    summary=dict(manifest,accepted=len(accepted),quarantined=len(rejects),duplicates=dup,revenue_qar=sum(totals.values()),months=len(gold))
    (root/"gold/model.json").write_text(json.dumps(artifact,indent=2))
    (root/"gold/summary.json").write_text(json.dumps(summary,indent=2))
    return summary,artifact

if __name__=="__main__":
    print(json.dumps(run(),indent=2))
