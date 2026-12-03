import pytest
from enterprise.revenue_contract import parse,validate
HEADER=b"external_key,unit_code,day,actual_qar,forecast_qar\n"
def test_valid():
    row=parse(HEADER+b"A,SYNTH-AUTO-V1,2026-06-01,12.34,11\n")[0]
    assert str(validate(row)[3])=="12.34"
@pytest.mark.parametrize("line",[b"A,U,2026-02-30,1,2",b"A,U,2026-06-01,NaN,2",b"A,U,2026-06-01,-1,2",b"A,U,2026-06-01,1.001,2"])
def test_invalid(line):
    with pytest.raises(ValueError): validate(parse(HEADER+line)[0])
def test_header():
    with pytest.raises(ValueError): parse(b"wrong\n1\n")
