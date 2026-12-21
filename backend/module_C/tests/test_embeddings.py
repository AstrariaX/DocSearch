import math
from types import SimpleNamespace

import pytest

from backend import config
from backend.module_C import embeddings, service
from contracts import DIM, ModelError


@pytest.mark.parametrize("query", ["", " \n\t", "检" * 501])
def test_query_length(query):
    with pytest.raises(ValueError):
        embeddings.embed_query(query)


def test_model_unavailable(monkeypatch):
    def unavailable():
        raise OSError("offline")

    monkeypatch.setattr(embeddings, "_model", unavailable)
    with pytest.raises(ModelError) as error:
        service.prepare_chunks(b"sample", "a.txt")
    assert isinstance(error.value.__cause__, OSError)
    with pytest.raises(ModelError):
        embeddings.embed_query("测试")


@pytest.mark.parametrize("result", [[], [[1.0]], [[0.0] * DIM], [[float("nan")] * DIM],
                                    [[1.0] * DIM]])
def test_reject_invalid_output(result):
    model = SimpleNamespace(encode=lambda *a, **kw: SimpleNamespace(tolist=lambda: result))
    with pytest.raises(ModelError):
        embeddings._encode(model, ["test"])


@pytest.fixture(scope="module")
def real_model():
    if not (config.MODEL_DIR / "model.safetensors").is_file():
        pytest.skip("需先运行 python -m scripts.model")
    return embeddings._model()


def check_vector(vector):
    assert len(vector) == DIM
    assert all(type(x) is float and math.isfinite(x) for x in vector)
    assert math.hypot(*vector) == pytest.approx(1, abs=1e-5)


@pytest.mark.parametrize("name,pages", [("database.txt", [None]), ("index.pdf", [1, 2])])
def test_real_samples(real_model, name, pages):
    raw = (config.ROOT / "fixtures" / name).read_bytes()
    chunks = service.prepare_chunks(raw, name)
    assert [c.page_no for c in chunks] == pages
    assert [c.chunk_index for c in chunks] == list(range(len(pages)))
    for c in chunks:
        check_vector(c.embedding)
        expected = real_model.encode(c.content, normalize_embeddings=True)
        assert c.embedding == pytest.approx(expected.tolist(), abs=1e-5)


def test_long_document(real_model):
    text = "数据库事务" * 230 + "END"
    chunks = service.prepare_chunks(text.encode(), "long.txt")
    assert len(chunks) > 1
    assert "".join(c.content for c in chunks) == text
    for i, c in enumerate(chunks):
        assert c.chunk_index == i and c.page_no is None
        assert len(real_model.tokenizer(c.content.lower())["input_ids"]) <= real_model.max_seq_length
        check_vector(c.embedding)


def test_internal_whitespace(real_model):
    text = "开头" + " " * 5000 + "结尾"
    parts = list(embeddings._split(real_model, text))
    assert all(part.strip() for part in parts)
    assert "".join(parts) == text


def test_real_query(real_model):
    assert embeddings._model() is real_model
    assert real_model.device.type == "cpu"
    actual = embeddings.embed_query("  事务 \n")
    expected = real_model.encode("为这个句子生成表示以用于检索相关文章：事务", normalize_embeddings=True)
    assert actual == pytest.approx(expected.tolist(), abs=1e-5)
    check_vector(actual)


def test_query_prefix_budget(real_model, monkeypatch):
    seen = []
    encode = embeddings._encode

    def capture(model, texts):
        seen.extend(texts)
        return encode(model, texts)

    monkeypatch.setattr(embeddings, "_encode", capture)
    query = "检" * 499 + "索"
    check_vector(embeddings.embed_query(query))
    assert len(seen) > 1
    assert "".join(s.removeprefix(embeddings._QUERY_PREFIX) for s in seen) == query
    for s in seen:
        assert s.startswith(embeddings._QUERY_PREFIX)
        assert len(real_model.tokenizer(s)["input_ids"]) <= real_model.max_seq_length
