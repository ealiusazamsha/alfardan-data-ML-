import pytest
from enterprise.external_contract import validate,chunks
E=dict(external_key="E1",unit_code="SYNTH-U",observed_at="2026-06-01T10:00:00+03:00",title="Synthetic disruption",source_url="https://example.invalid/event",latitude="25.3",longitude="51.5",severity="4",probability="0.5",exposure_qar="100")
def test_event(): assert validate(E,"external_event")[-1]==100
@pytest.mark.parametrize("k,v",[("latitude","91"),("longitude","181"),("probability","1.1"),("severity","6"),("observed_at","2026-06-01T10:00:00"),("source_url","https://example.com")])
def test_invalid(k,v):
    with pytest.raises(ValueError): validate(dict(E,**{k:v}),"external_event")
def test_chunks():
    c=chunks("a"*2000)
    assert list(map(len,c))==[1000,1000,200]
    assert chunks("x")==["x"]
