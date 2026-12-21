"""BGE 推理只使用 scripts.model 已校验的本地快照。"""
import math
from functools import lru_cache
from threading import Lock

from backend import config
from contracts import DIM, ModelError

from .schemas import TextPage

_QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："
# 共享 tokenizer 的截断设置会被 encode 修改，分块计数和推理串行使用。
_lock = Lock()


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(str(config.MODEL_DIR), device="cpu", local_files_only=True)


def _split(model, text: str, prefix: str = ""):
    """限制每次分词的输入规模，逐块复核含特殊标记的长度，始终切原文。"""
    limit = min(model.max_seq_length, model.tokenizer.model_max_length)
    start = 0
    pending = 0
    while start < len(text):
        end = min(len(text), start + 4 * limit)
        while True:
            piece = text[start:end]
            # 与 SentenceTransformer 的 Transformer.tokenize 预处理保持一致。
            value = (prefix + piece).strip()
            if model[0].do_lower_case:
                value = value.lower()
            tokens = model.tokenizer(value, truncation=False, verbose=False)["input_ids"]
            if len(tokens) <= limit:
                break
            if end - start <= 1:
                raise ModelError("模型无法容纳单个字符")
            # 中文通常一字一 token，其他语种重新分词后再判断。
            end -= min(len(tokens) - limit, (end - start) * 3 // 4)
        if piece.strip():
            # 长空白间隔归入下一块，避免生成纯空白块或丢失正文中的间隔。
            yield text[pending:end]
            pending = end
        start = end


def _encode(model, texts: list[str]) -> list[list[float]]:
    vectors = model.encode(texts, batch_size=16, normalize_embeddings=True,
                           show_progress_bar=False).tolist()
    if len(vectors) != len(texts):
        raise ModelError("模型返回数量异常")
    for vector in vectors:
        if (len(vector) != DIM or not all(type(x) is float and math.isfinite(x) for x in vector)
                or not math.isclose(math.hypot(*vector), 1.0, abs_tol=1e-5)):
            raise ModelError("模型返回无效向量")
    return vectors


def encode_pages(pages: list[TextPage]) -> list[tuple[TextPage, list[float]]]:
    with _lock:
        try:
            model = _model()
            parts = [TextPage(page.page_no, piece) for page in pages
                     for piece in _split(model, page.content)]
            vectors = _encode(model, [p.content for p in parts])
            return list(zip(parts, vectors, strict=True))
        except Exception as exc:
            raise ModelError("文档向量生成失败") from exc


def embed_query(text: str) -> list[float]:
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 500:
        raise ValueError("检索文本须为 1 至 500 字")
    with _lock:
        try:
            model = _model()
            inputs = [_QUERY_PREFIX + p for p in _split(model, text.strip(), _QUERY_PREFIX)]
            vectors = _encode(model, inputs)
            if len(vectors) == 1:
                return vectors[0]
            # 500 字查询加指令后可能超限，每段都保留指令，合并后再归一化。
            total = [sum(column) for column in zip(*vectors, strict=True)]
            norm = math.hypot(*total)
            if not norm:
                raise ModelError("查询向量无法归一化")
            return [v / norm for v in total]
        except Exception as exc:
            raise ModelError("查询向量生成失败") from exc
