import pytest
from decimal import Decimal
from enterprise.automotive_contract import HEADERS,parse,validate
def row(domain,tail):
    return parse((",".join(HEADERS[domain])+"\nA,SYNTH-U,L,2026-06-01,"+tail+"\n").encode(),domain)[0]
@pytest.mark.parametrize("domain,tail,expected",[
 ("stock_movement","SYNTH-P,-4",(-4,Decimal(0))),
 ("service_completed","SYNTH-S,125.25",(1,Decimal("125.25"))),
 ("warranty_claim","SYNTH-W,150",(1,Decimal("150"))),
 ("purchase_line","SYNTH-P,SYNTH-SUP,3,10.25",(3,Decimal("30.75")))])
def test_valid(domain,tail,expected):
    assert validate(row(domain,tail),domain)[-2:]==expected
@pytest.mark.parametrize("domain,tail",[
 ("stock_movement","SYNTH-P,0"),("stock_movement","REAL-P,1"),
 ("service_completed","SYNTH-S,-1"),("warranty_claim","SYNTH-W,NaN"),
 ("purchase_line","SYNTH-P,SYNTH-SUP,0,1"),
 ("purchase_line","SYNTH-P,SYNTH-SUP,999999999,9999999999999999")])
def test_invalid(domain,tail):
    with pytest.raises(ValueError): validate(row(domain,tail),domain)
