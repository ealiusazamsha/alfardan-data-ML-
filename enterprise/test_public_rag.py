import pytest
from enterprise.public_rag import embed
def test_unconfigured_embedding(monkeypatch):
    monkeypatch.delenv("ALFARDAN_EMBED_MODEL",raising=False)
    with pytest.raises(ValueError): embed("test")
def test_wrong_dimensions(monkeypatch):
    monkeypatch.setenv("ALFARDAN_EMBED_MODEL","test")
    monkeypatch.setattr("enterprise.public_rag.local_call",lambda *a:{"embeddings":[[1,2]]})
    with pytest.raises(ValueError): embed("test")
