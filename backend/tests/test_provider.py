"""Offline provider contract checks. No actual credentials, DNS or API calls."""
import asyncio
from io import BytesIO

import httpx
import pytest

from backend.app import create_app
from backend.app.adapters import openai


@pytest.fixture
def client(tmp_path, monkeypatch):
    for key in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.setenv(key, "")
    http = httpx.AsyncClient
    sent = []

    async def dns(loop, host, port, **kwargs):
        ip = "10.1.2.3" if host in ("token.nbu.edu.cn", "private.example") else "93.184.216.34"
        return [(None, None, None, None, (ip, port))]

    def handler(req):
        sent.append(req)
        assert req.headers["authorization"] == "Bearer dummy"
        assert req.extensions["sni_hostname"] == req.headers["host"]
        if req.url.path.endswith("/models"):
            if req.headers["host"] == "manual.example":
                return httpx.Response(404)
            return httpx.Response(200, json={"data": [{"id": "demo"}, {"id": "demo"}]})
        assert req.url.path.endswith("/chat/completions")
        if b"slow-model" in req.content:
            raise httpx.ReadTimeout("private")
        if b"quota-model" in req.content:
            return httpx.Response(429, text="private")
        if b"bad-model" in req.content:
            return httpx.Response(401, text="private")
        text = "OK" if b"Reply only" in req.content else "回答 [1]"
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})

    monkeypatch.setattr(asyncio.BaseEventLoop, "getaddrinfo", dns)
    monkeypatch.setattr(openai.httpx, "AsyncClient",
                        lambda **kw: http(transport=httpx.MockTransport(handler), **kw))
    return create_app(tmp_path / "course.sqlite3").test_client(), sent


@pytest.mark.parametrize("base", ["https://api.openai.com/v1", "https://relay.example/custom/v1/",
                                  "https://token.nbu.edu.cn/v1/"])
def test_provider(client, base):
    c, sent = client
    patch = dict(base_url=base, api_key="dummy", consent=True, model="demo")
    assert c.post("/api/config/models", json=patch).json == {"models": ["demo"]}
    assert c.post("/api/config/test", json=patch).json["ok"]
    assert b"Reply only" in sent[-1].content
    assert c.get("/api/config").json["mode"] == "local"
    result = c.patch("/api/config", json=dict(patch, mode="online"))
    assert result.json["mode"] == "online" and b"dummy" not in result.data
    assert c.post("/api/ingest", data={"file": (BytesIO("软件测试保障质量".encode()), "private.txt")}).status_code == 201
    q = dict(question="软件测试")
    c.post("/api/query", json=dict(q, task="search"))
    c.post("/api/query", json=dict(question="什么是量子力学"))
    assert len(sent) == 2
    r = c.post("/api/query", json=q).json
    assert r["mode_used"] == "online" and r["citations"][0]["number"] == 1
    assert b"private.txt" not in sent[-1].content
    assert c.post("/api/config/test", json=dict(base_url="https://other.example/v1", consent=True)).status_code == 409
    assert len(sent) == 3
    c.patch("/api/config", json=dict(mode="online", consent=True, model="bad-model"))
    r = c.post("/api/query", json=q).json
    assert r["mode_used"] == "local" and r["reason"] == "AUTH_FAILED"
    assert "软件测试" in r["answer"]
    c.patch("/api/config", json={"mode": "local"})
    assert c.post("/api/query", json=q).json["mode_used"] == "local"
    assert len(sent) == 4


def test_manual_model_and_validation(client):
    c, sent = client
    patch = dict(base_url="https://manual.example/v1", consent=True, api_key="dummy", model="custom")
    assert c.post("/api/config/models", json=patch).json["error"]["code"] == "MODELS_UNAVAILABLE"
    assert c.post("/api/config/test", json=patch).json["ok"]
    assert c.post("/api/config/test", json=dict(patch, consent=False)).status_code == 409
    for url in ("http://relay.example", "https://relay.example/v1?key=x", "https://relay.example/v1/models"):
        assert c.post("/api/config/test", json=dict(patch, base_url=url)).status_code == 400
    assert len(sent) == 2


@pytest.mark.parametrize("base", ["https://private.example/v1", "https://token.nbu.edu.cn/v2",
                                  "https://token.nbu.edu.cn:8443/v1"])
def test_campus_scope(client, base):
    c, sent = client
    r = c.post("/api/config/models", json=dict(base_url=base, consent=True, api_key="dummy"))
    assert r.status_code == 502 and not sent


@pytest.mark.parametrize("model,code", [
    ("bad-model", "AUTH_FAILED"), ("slow-model", "TIMEOUT"), ("quota-model", "QUOTA")
])
def test_probe_errors(client, model, code):
    c, _ = client
    response = c.post("/api/config/test", json=dict(model=model, consent=True, api_key="dummy"))
    assert response.json["error"]["code"] == code
    assert b"private" not in response.data and b"dummy" not in response.data
    assert c.get("/api/config").json["has_api_key"] is False
