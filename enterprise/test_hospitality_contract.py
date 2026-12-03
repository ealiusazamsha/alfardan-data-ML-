import pytest
from decimal import Decimal
from enterprise.hospitality_contract import HEADERS,parse,validate
def row(domain,tail):
    return parse((",".join(HEADERS[domain])+"\nA,SYNTH-U,L,2026-06-01,"+tail+"\n").encode(),domain)[0]
def test_stay():
    assert validate(row("reservation_completed","SYNTH-R,2026-06-04,300"),"reservation_completed")[5:8]==(3,Decimal(300),Decimal(0))
def test_food():
    assert validate(row("food_sale_line","SYNTH-P,3,12.25,4.10"),"food_sale_line")[5:8]==(3,Decimal("36.75"),Decimal("12.30"))
def test_maintenance():
    assert validate(row("maintenance_completed","SYNTH-A,250"),"maintenance_completed")[5:8]==(1,Decimal(0),Decimal(250))
@pytest.mark.parametrize("domain,tail",[
 ("reservation_completed","SYNTH-R,2026-06-01,300"),
 ("reservation_completed","SYNTH-R,2028-06-01,300"),
 ("food_sale_line","SYNTH-P,0,1,1"),
 ("food_sale_line","SYNTH-P,999999999,9999999999999999,0"),
 ("maintenance_completed","REAL-A,250"),
 ("maintenance_completed","SYNTH-A,-1")])
def test_invalid(domain,tail):
    with pytest.raises(ValueError): validate(row(domain,tail),domain)
