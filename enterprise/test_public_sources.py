import json
import pytest
from enterprise.public_sources import decode
from enterprise.public_analytics import aggregate,profile
def test_qatar_fields_preserved():
    assert decode("qatar_accommodation",b'[{"metric":3,"segment":"A"}]')==[{"metric":3,"segment":"A"}]
def test_geojson_coordinates():
    f={"type":"FeatureCollection","features":[{"id":"test","geometry":{"type":"Point","coordinates":[51,25,10]},"properties":{"type":"earthquake","mag":4,"place":"fixture","time":1700000000000,"updated":1700000001000}}]}
    rows=decode("usgs_earthquakes",json.dumps(f).encode())
    assert rows[0]["longitude"]==51 and rows[0]["latitude"]==25
    f["features"][0]["geometry"]["coordinates"][1]=100
    with pytest.raises(ValueError): decode("usgs_earthquakes",json.dumps(f).encode())
def test_group_filter():
    rows=[{"day":"A","n":2,"segment":"x"},{"day":"A","n":8,"segment":"y"},{"day":"B","n":3,"segment":"x"}]
    assert aggregate(rows,"day","n","sum","segment","x")==[{"label":"A","value":2,"records":1},{"label":"B","value":3,"records":1}]
def test_numeric_guard():
    with pytest.raises(ValueError): aggregate([{"d":"A","n":"not numeric"}],"d","n","sum")
def test_profile():
    assert profile([{"n":1},{"n":None}])[0]["numeric"]==1
