from pilot.pipeline import run
def test_pipeline(tmp_path):
    s,m=run(tmp_path)
    assert s["source_rows"]==722
    assert s["accepted"]==720
    assert s["duplicates"]==1
    assert s["quarantined"]==1
    assert s["months"]==36
    assert s["revenue_qar"]>0
    assert m["next_period"]=="2026-12"
    assert m["selected"] in m["test_mae_qar"]
    assert run(tmp_path)==(s,m)
