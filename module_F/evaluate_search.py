"""在独立空文档库评估检索。运行 python -m module_F.evaluate_search。"""
import csv
import os
from contextlib import ExitStack
from pathlib import Path
from statistics import mean

from backend.db.connection import connect, require_test
from backend.module_B import service as documents
from backend.module_D import service as search
from contracts import Comparison, ModelError, PendingModule
from module_F.corpus import DOCUMENTS, LABELS

K = 5


def _require_test_mode() -> None:
    if os.getenv("DOCSEARCH_TEST") != "1":
        raise RuntimeError("检索评估须显式设置 DOCSEARCH_TEST=1")


def evaluate_search(queries: list[str]) -> list[Comparison]:
    """对同一查询分别取前五个块。这里保留顺序和重复 ID，计算文档指标时再去重。"""
    _require_test_mode()
    if not isinstance(queries, list) or any(
        not isinstance(q, str) or not 1 <= len(q.strip()) <= 500 for q in queries
    ):
        raise ValueError("每个查询必须是去除首尾空白后长度为 1 至 500 的字符串")
    results = []
    for query in queries:
        q = query.strip()
        keyword = search.keyword_search(q, limit=K)
        semantic = search.semantic_search(q, limit=K)
        results.append(Comparison(q, [h.document_id for h in keyword], [h.document_id for h in semantic]))
    return results


def _score(ids: dict[str, int]) -> list[dict]:
    cases = [(kind, query, relevant) for literal, rewrite, relevant in LABELS
             for kind, query in (("字面", literal), ("改写", rewrite))]
    comparisons = evaluate_search([q for _, q, _ in cases])
    names = {value: name for name, value in ids.items()}
    rows = []
    for (kind, query, relevant), result in zip(cases, comparisons, strict=True):
        for mode, hits in (("keyword", result.keyword_ids), ("semantic", result.semantic_ids)):
            if len(hits) > K or not set(hits) <= names.keys():
                raise RuntimeError("返回的块数超过上限或命中了语料集以外的文档")
            found = [names[i] for i in hits]
            count = len(set(found).intersection(relevant))
            rows.append({
                "类型": kind, "查询": query, "模式": mode,
                "相关文档": "|".join(relevant), "命中文档": "|".join(found),
                "块对应文档ID": "|".join(map(str, hits)),
                "Recall@5": count / len(relevant), "Hit@5": int(count > 0),
            })
    return rows


def _run() -> None:
    _require_test_mode()
    with connect(test=True) as conn:
        require_test(conn)
        if conn.info.dbname != "docsearch_eval_test":
            raise RuntimeError("请单独初始化 docsearch_eval_test，不加 --seed")
        if conn.execute("SELECT 1 FROM documents LIMIT 1").fetchone():
            raise RuntimeError("评估库已有文档，停止以免混入其他语料或模拟向量")

    # B 提交后，D 的独立连接才可见这些块。异常时也只清理本轮成功上传的文档。
    with ExitStack() as cleanup:
        ids = {}
        for key, body in DOCUMENTS.items():
            doc_id = documents.upload_document(body.encode("utf-8"), key + ".txt", key)
            cleanup.callback(documents.delete_document, doc_id)
            ids[key] = doc_id
        rows = _score(ids)

    path = Path(__file__).parent / "results" / "检索效果.csv"
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for kind in ("字面", "改写"):
        for mode in ("keyword", "semantic"):
            group = [r for r in rows if r["类型"] == kind and r["模式"] == mode]
            recall = mean(r["Recall@5"] for r in group)
            hit = mean(r["Hit@5"] for r in group)
            print(f"{kind} {mode} n={len(group)} Recall@5={recall:.2%} Hit@5={hit:.2%}")
    print(f"评估完成，已保存 {path.name}。测试库保留检索历史。")


if __name__ == "__main__":
    try:
        _run()
    except PendingModule as exc:
        raise SystemExit(f"真实模块尚未交付，本轮未生成结果。{exc}") from None
    except ModelError:
        raise SystemExit("真实模型不可用，本轮未生成结果。请检查模型安装和离线加载。") from None
