"""Agent 流式接口测试：事件顺序、多路检索、多轮上下文与校验。"""
import io
import json

import pytest

from backend.app import create_app
from backend.app.services.agent import plan_subqueries

SAMPLE = (
    "# 回归测试\n\n回归测试用于检查软件变更是否破坏了已有功能。\n\n"
    "# 黑盒测试\n\n黑盒测试不关注内部结构，只验证输入输出。\n\n"
    "# 白盒测试\n\n白盒测试关注内部逻辑，覆盖语句与分支。\n"
)


@pytest.fixture()
def client(tmp_path):
    app = create_app(db_path=tmp_path / "course.sqlite3")
    app.config.update(TESTING=True)
    client = app.test_client()
    client.post(
        "/api/ingest",
        data={"file": (io.BytesIO(SAMPLE.encode()), "软件测试.md")},
        content_type="multipart/form-data",
    )
    return client


def events(response):
    parsed = []
    for block in response.get_data(as_text=True).strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        parsed.append((lines["event"], json.loads(lines["data"])))
    return parsed


def test_agent_stream_local(client):
    response = client.post("/api/agent/stream", json={"question": "什么是回归测试？"})
    assert response.status_code == 200
    assert response.mimetype == "text/event-stream"

    parsed = events(response)
    names = [name for name, _ in parsed]
    assert names[0] == "step"
    assert "sources" in names
    assert "delta" in names
    assert names[-1] == "done"

    steps = [data for name, data in parsed if name == "step"]
    assert {s["id"] for s in steps} == {"plan", "search", "read", "generate", "verify"}

    sources = next(data for name, data in parsed if name == "sources")
    assert sources["hits"]
    assert sources["hits"][0]["matched_terms"]

    streamed = "".join(data["text"] for name, data in parsed if name == "delta")
    done = parsed[-1][1]
    assert done["status"] == "answered"
    assert done["mode_used"] == "local"
    assert streamed == done["answer"]
    assert "[1]" in done["answer"]
    assert done["citations"]
    assert done["followups"]
    assert done["verification"]["ok"] is True
    tools = [data for name, data in parsed if name == "tool"]
    assert tools and all(t["name"] == "search" and "count" in t for t in tools)
    assert sources["hits"][0]["signals"] is not None


def test_agent_compare_covers_both_topics(client):
    parsed = events(client.post(
        "/api/agent/stream",
        json={"question": "黑盒测试和白盒测试有什么区别？", "top_k": 3}))
    done = parsed[-1][1]
    assert done["status"] == "answered"
    assert "黑盒测试" in done["answer"]
    assert "白盒测试" in done["answer"]


def test_agent_refused_without_evidence(client):
    parsed = events(client.post(
        "/api/agent/stream", json={"question": "什么是量子纠缠？"}))
    done = parsed[-1][1]
    assert done["status"] == "refused"
    assert done["citations"] == []


def test_agent_validation(client):
    assert client.post("/api/agent/stream", json={"question": ""}).status_code == 400
    assert client.post("/api/agent/stream", json={
        "question": "回归测试", "history": [{"role": "system", "content": "x"}],
    }).status_code == 400
    assert client.post("/api/agent/stream", json={
        "question": "回归测试", "document_ids": [1]}).status_code == 400


def test_plan_subqueries_uses_history_for_followup():
    history = [
        {"role": "user", "content": "什么是回归测试？"},
        {"role": "assistant", "content": "回归测试用于检查变更。"},
    ]
    subqueries, _, contextual = plan_subqueries("那它什么时候做呢？", history)
    assert contextual is True
    assert any("回归测试" in item for item in subqueries)

    subqueries, topics, contextual = plan_subqueries("黑盒测试和白盒测试有什么区别？", [])
    assert topics == ["黑盒测试", "白盒测试"]
    assert contextual is False
    assert len(subqueries) >= 3
