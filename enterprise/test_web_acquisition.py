import pytest
from enterprise.web_acquisition import fetch,extract
def test_unapproved_path():
    with pytest.raises(ValueError): fetch("/private","text/html")
def test_inert_text():
    assert "secret_script" not in extract(b"<script>secret_script</script><p>"+b"public text "*30+b"</p>")
