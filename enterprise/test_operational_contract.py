import pytest
from decimal import Decimal
from enterprise.operational_contract import parse,validate,HEADERS
def row(domain,line):
    return parse((",".join(HEADERS[domain])+"\n"+line+"\n").encode(),domain)[0]
def test_sale():
    assert validate(row("vehicle_sales","A,SYNTH-U,L1,2026-06-01,123.45"),"vehicle_sales")[-3:]==(1,None,Decimal("123.45"))
def test_occupancy():
    assert validate(row("room_occupancy","A,SYNTH-U,L1,2026-06-01,7,10,700"),"room_occupancy")[-3:]==(7,10,Decimal("700"))
@pytest.mark.parametrize("line",["A,SYNTH-U,L1,2026-06-01,11,10,700","A,SYNTH-U,L1,2026-06-01,0,10,700","A,SYNTH-U,L1,2026-02-30,7,10,700","A,SYNTH-U,L1,2026-06-01,7,10,NaN"])
def test_invalid(line):
    with pytest.raises(ValueError): validate(row("room_occupancy",line),"room_occupancy")
