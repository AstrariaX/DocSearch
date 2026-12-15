import inspect
from importlib import import_module
from typing import get_type_hints
import pytest
import pymupdf
from streamlit.testing.v1 import AppTest

import contracts
from backend.config import ROOT, settings
from backend.db.connection import vector_param
from mocks import c, e

APIS = [v for k,v in vars(contracts).items() if k.startswith("module_")]


def same(api, impl):
    for key in vars(api):
        if not key.startswith("_"):
            original = getattr(api, key)
            actual = getattr(impl, key)
            assert inspect.signature(original, eval_str=True) == inspect.signature(actual, eval_str=True), key
            assert get_type_hints(original) == get_type_hints(actual)


@pytest.mark.parametrize("api", APIS)
def test_import_and_signature(api):
    same(api, import_module(api.__doc__))


def test_samples():
    assert "事务" in (ROOT / "fixtures/database.txt").read_text(encoding="utf8")
    with pymupdf.open(str(ROOT / "fixtures/index.pdf")) as pdf:
        assert len(pdf) == 2 and "Cosine" in pdf[1].get_text()


def test_navigation(monkeypatch):
    from frontend import api_client
    def unavailable(*args, **kwargs):
        raise api_client.ApiError(0, "无法访问后端")
    monkeypatch.setattr(api_client, "request", unavailable)
    ui = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=20).run()
    assert len(ui.radio[0].options) == 3
    for option in ui.radio[0].options:
        ui.radio[0].set_value(option).run()
        assert not ui.exception and ui.title[0].value == option


@pytest.mark.parametrize("bad", [[0.0]*512, [1.0]*511, [float("nan")]*512])
def test_vector(bad):
    with pytest.raises(ValueError):
        vector_param(bad)


def test_isolation(monkeypatch):
    monkeypatch.setenv("TEST_DB_NAME", "same_test")
    monkeypatch.setenv("DB_NAME", "same_test")
    with pytest.raises(ValueError):
        settings(True)


@pytest.mark.mock
def test_doubles():
    same(contracts.module_C_service, c)
    same(contracts.module_C_embeddings, c)
    same(contracts.module_E_history, e)
    chunk, = c.prepare_chunks(b"data", "a.txt")
    assert isinstance(chunk, contracts.Chunk) and chunk.page_no is None
    assert len(chunk.embedding) == 512 and sum(chunk.embedding) == 1
    assert c.prepare_chunks(b"data", "a.pdf")[0].page_no == 1
    with pytest.raises(ValueError):
        c.embed_query(" ")
    e.calls.clear()
    assert e.record_search("索引", "semantic", 1)
    assert e.calls.pop() == ("索引", "semantic", 1, None)
