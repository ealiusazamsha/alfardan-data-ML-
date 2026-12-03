import pytest
from enterprise.finance_contract import HEADER,parse,validate_group
def group(a,b):
    raw=(",".join(HEADER)+"\n"+a+"\n"+b+"\n").encode()
    return next(iter(parse(raw).values()))
A="J,L1,SYNTH-U,2026-06-01,SYNTH-CASH,12.34,0"
B="J,L2,SYNTH-U,2026-06-01,SYNTH-REV,0,12.34"
def test_balanced():
    assert len(validate_group(group(A,B)))==2
@pytest.mark.parametrize("b",[B.replace("12.34","12.35"),B.replace("L2","L1"),B.replace("2026-06-01","2026-06-02"),B.replace("SYNTH-REV","REAL-REV"),B.replace(",0,12.34",",1,12.34")])
def test_invalid_journal(b):
    with pytest.raises(ValueError): validate_group(group(A,b))
