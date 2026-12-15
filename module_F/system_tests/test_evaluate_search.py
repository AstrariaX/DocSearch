"""替身只验证 F 的编排、隔离和指标，不能据此报告真实模型的效果。"""
from unittest.mock import MagicMock, Mock, call

import pytest

from contracts import Comparison, Hit, PendingModule
from module_F import evaluate_search as evaluation
from module_F.corpus import DOCUMENTS, LABELS


def test_corpus_pairs_have_unambiguous_literal_labels():
    for exact, rewrite, relevant in LABELS:
        matches = {key for key, body in DOCUMENTS.items() if exact.lower() in body.lower()}
        assert matches == set(relevant)
        assert all(rewrite not in body for body in DOCUMENTS.values())


@pytest.mark.mock
def test_checks_mode_and_whole_batch_before_recording_history(monkeypatch):
    keyword = Mock()
    monkeypatch.setattr(evaluation.search, "keyword_search", keyword)
    monkeypatch.delenv("DOCSEARCH_TEST", raising=False)
    with pytest.raises(RuntimeError, match="DOCSEARCH_TEST"):
        evaluation.evaluate_search(["文档"])
    monkeypatch.setenv("DOCSEARCH_TEST", "1")
    for bad in (" ", "文" * 501, None):
        with pytest.raises(ValueError):
            evaluation.evaluate_search(["索引", bad])
    assert evaluation.evaluate_search([]) == []
    keyword.assert_not_called()


@pytest.mark.mock
def test_keeps_block_ranking_and_propagates_pending(monkeypatch):
    hits = [Hit(i, "f.txt", "标题", n, None, "块", 0.9) for n, i in enumerate([9, 3, 9])]
    keyword = Mock(return_value=[])
    semantic = Mock(return_value=hits)
    monkeypatch.setattr(evaluation.search, "keyword_search", keyword)
    monkeypatch.setattr(evaluation.search, "semantic_search", semantic)
    assert evaluation.evaluate_search([" 事务 "]) == [Comparison("事务", [], [9, 3, 9])]
    for fn in (keyword, semantic):
        fn.assert_called_once_with("事务", limit=5)
    semantic.side_effect = PendingModule("D")
    with pytest.raises(PendingModule):
        evaluation.evaluate_search(["回滚"])


@pytest.mark.mock
def test_document_recall_counts_duplicate_chunks_once(monkeypatch):
    monkeypatch.setattr(evaluation, "LABELS", (("索引", "查询", ("btree", "hash")),))
    monkeypatch.setattr(evaluation, "evaluate_search", lambda qs: [
        Comparison(q, [], [7, 7, 1]) for q in qs
    ])
    rows = evaluation._score({"btree": 7, "hash": 9, "merge": 1})
    assert [(r["Recall@5"], r["Hit@5"]) for r in rows] == [(0, 0), (0.5, 1)] * 2
    assert rows[1]["命中文档"] == "btree|btree|merge"


@pytest.mark.mock
def test_rejects_existing_documents_and_cleans_only_own_uploads(monkeypatch):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    conn.info.dbname = "docsearch_eval_test"
    monkeypatch.setattr(evaluation, "connect", Mock(return_value=conn))
    monkeypatch.setattr(evaluation, "require_test", Mock())
    upload = Mock(side_effect=[92, 93, PendingModule("B")])
    delete = Mock()
    monkeypatch.setattr(evaluation.documents, "upload_document", upload)
    monkeypatch.setattr(evaluation.documents, "delete_document", delete)
    cursor = conn.execute.return_value
    cursor.fetchone.return_value = (1,)
    with pytest.raises(RuntimeError, match="已有文档"):
        evaluation._run()
    upload.assert_not_called()
    delete.assert_not_called()
    cursor.fetchone.return_value = None
    with pytest.raises(PendingModule):
        evaluation._run()
    assert delete.call_args_list == [call(93), call(92)]
