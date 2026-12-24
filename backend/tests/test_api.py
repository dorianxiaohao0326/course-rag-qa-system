"""API 集成测试：导入去重、统计、详情分页、查询过滤与校验。"""
import io

import pytest

from backend.app import create_app

SAMPLE = "# 回归测试\n\n回归测试用于检查软件变更是否破坏了已有功能。\n\n# 黑盒测试\n\n黑盒测试不关注内部结构，只验证输入输出。\n"
OTHER = "瀑布模型按阶段顺序推进，敏捷开发以短迭代交付。\n"


@pytest.fixture()
def client(tmp_path):
    app = create_app(db_path=tmp_path / "course.sqlite3")
    app.config.update(TESTING=True)
    return app.test_client()


def ingest(client, name, text):
    return client.post(
        "/api/ingest",
        data={"file": (io.BytesIO(text.encode()), name)},
        content_type="multipart/form-data",
    )


def test_health_and_stats(client):
    health = client.get("/api/health").get_json()
    assert health["status"] == "ok"
    assert health["document_count"] == 0

    assert ingest(client, "软件测试.md", SAMPLE).status_code == 201
    assert ingest(client, "生命周期.txt", OTHER).status_code == 201

    stats = client.get("/api/stats").get_json()
    assert stats["document_count"] == 2
    assert stats["chunk_count"] >= 3
    assert stats["total_chars"] > 0
    assert stats["formats"] == {"md": 1, "txt": 1}
    assert stats["revision"] == 2


def test_duplicate_ingest_returns_existing(client):
    first = ingest(client, "软件测试.md", SAMPLE)
    assert first.status_code == 201
    assert first.get_json()["duplicate"] is False

    again = ingest(client, "改名后的副本.md", SAMPLE)
    assert again.status_code == 200
    body = again.get_json()
    assert body["duplicate"] is True
    assert body["document"]["id"] == first.get_json()["document"]["id"]
    assert body["warnings"]

    docs = client.get("/api/documents").get_json()["documents"]
    assert len(docs) == 1
    assert docs[0]["char_count"] > 0


def test_document_detail_pagination(client):
    doc_id = ingest(client, "软件测试.md", SAMPLE).get_json()["document"]["id"]

    page = client.get(f"/api/documents/{doc_id}?offset=0&limit=1").get_json()
    assert page["document"]["id"] == doc_id
    assert page["total"] >= 2
    assert len(page["chunks"]) == 1
    assert page["chunks"][0]["ordinal"] == 1
    assert page["chunks"][0]["location"]["title"] == "回归测试"

    rest = client.get(f"/api/documents/{doc_id}?offset=1&limit=100").get_json()
    assert rest["chunks"][0]["ordinal"] == 2

    assert client.get("/api/documents/missing").status_code == 404
    assert client.get(f"/api/documents/{doc_id}?limit=0").status_code == 400
    assert client.get(f"/api/documents/{doc_id}?offset=-1").status_code == 400
    assert client.get(f"/api/documents/{doc_id}?offset=abc").status_code == 400


def test_query_scope_min_score_and_meta(client):
    doc_id = ingest(client, "软件测试.md", SAMPLE).get_json()["document"]["id"]
    ingest(client, "生命周期.txt", OTHER)

    result = client.post("/api/query", json={
        "question": "什么是回归测试？", "task": "answer", "top_k": 3,
    }).get_json()
    assert result["status"] == "answered"
    assert result["citations"]
    assert result["hits"][0]["matched_terms"]
    assert result["elapsed_ms"] >= 0
    assert result["corpus_revision"] == 2
    assert result["scoped"] is False

    scoped = client.post("/api/query", json={
        "question": "什么是回归测试？", "task": "search",
        "document_ids": [doc_id],
    }).get_json()
    assert scoped["scoped"] is True
    assert scoped["hits"]
    assert all(h["document_id"] == doc_id for h in scoped["hits"])

    strict = client.post("/api/query", json={
        "question": "回归测试", "task": "search", "min_score": 0.99,
    }).get_json()
    assert strict["hits"] == []
    assert strict["reason"] == "NO_MATCH"


def test_query_validation(client):
    assert client.post("/api/query", json={"question": ""}).status_code == 400
    assert client.post("/api/query", json={
        "question": "回归测试", "document_ids": "x"}).status_code == 400
    assert client.post("/api/query", json={
        "question": "回归测试", "min_score": 2}).status_code == 400
    assert client.post("/api/query", json={
        "question": "回归测试", "unknown": 1}).status_code == 400


def test_delete_and_empty_library(client):
    doc_id = ingest(client, "软件测试.md", SAMPLE).get_json()["document"]["id"]
    assert client.delete(f"/api/documents/{doc_id}").status_code == 200
    assert client.delete(f"/api/documents/{doc_id}").status_code == 404

    result = client.post("/api/query", json={"question": "什么是回归测试？"}).get_json()
    assert result["status"] == "refused"
    assert result["reason"] == "EMPTY_LIBRARY"
