"""Offline unit tests and disposable PostgreSQL integration checks."""
import pytest
from enterprise.public_rag import embed_many
def test_batch_count(monkeypatch):
    monkeypatch.setattr("enterprise.public_rag.local_call",lambda *a:{"embeddings":[]})
    with pytest.raises(ValueError): embed_many(["a"],"fixture")
def test_batch_valid(monkeypatch):
    monkeypatch.setattr("enterprise.public_rag.local_call",lambda *a:{"embeddings":[[1.0]*384,[2.0]*384]})
    assert len(embed_many(["a","b"],"fixture"))==2
def test_batch_limit():
    with pytest.raises(ValueError): embed_many(["a"]*17,"fixture")
