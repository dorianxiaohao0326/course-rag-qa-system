"""混合检索排序测试：标题命中、术语查询、比较问题双侧覆盖。"""
from backend.app.adapters.retrieval import HybridRetriever, query_terms


def chunk(cid, text, title=None, doc="d1"):
    return {
        "chunk_id": cid, "document_id": doc, "filename": "课件.md",
        "ordinal": 1, "text": text,
        "location": {"unit": "line", "start": 1, "end": 1, "title": title},
    }


CORPUS = [
    chunk("c1", "回归测试用于检查软件变更是否破坏了已有功能，需要重跑原有用例。", "回归测试"),
    chunk("c2", "黑盒测试不关注内部结构，只根据规格说明验证输入与输出。", "黑盒测试"),
    chunk("c3", "白盒测试关注程序内部逻辑，覆盖语句、分支与路径。", "白盒测试"),
    chunk("c4", "今天的课程安排包括签到、分组讨论和课后作业说明。", "课程安排"),
]


def test_definition_query_ranks_titled_chunk_first():
    hits, missing, _ = HybridRetriever(CORPUS).search("什么是回归测试？", 3, [])
    assert hits[0]["chunk_id"] == "c1"
    assert "回归测试" in hits[0]["matched_terms"]
    assert missing == []


def test_compare_query_covers_both_sides():
    hits, missing, _ = HybridRetriever(CORPUS).search(
        "黑盒测试和白盒测试有什么区别？", 2, ["黑盒测试", "白盒测试"])
    assert {h["chunk_id"] for h in hits} == {"c2", "c3"}
    assert missing == []


def test_document_filter_and_min_score():
    corpus = CORPUS + [chunk("c5", "回归测试也要覆盖支付模块的变更。", "回归测试", doc="d2")]
    retriever = HybridRetriever(corpus)
    hits, _, _ = retriever.search("回归测试", 5, [], document_ids=["d2"])
    assert [h["chunk_id"] for h in hits] == ["c5"]
    hits, _, _ = retriever.search("回归测试", 5, [], min_score=0.99)
    assert hits == []


def test_scores_are_normalized_and_sorted():
    hits, _, _ = HybridRetriever(CORPUS).search("测试", 4, [])
    scores = [h["score"] for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 1 for s in scores)


def test_query_terms_extracts_latin_and_topics():
    terms = query_terms("什么是 TF-IDF 检索？", ["tf-idf"], "tf-idf")
    assert "tf-idf" in terms
