from uuid import uuid4

from flask import Blueprint, Response, request, session

from .domain import Problem, invalid
from .services.agent import validate_agent

VERSION = "2.0"


def api_routes(documents, queries, config, agent=None):
    api = Blueprint("api", __name__, url_prefix="/api")

    def payload():
        value = request.get_json(silent=True)
        if not isinstance(value, dict):
            invalid("请提交 JSON 对象")
        return value

    def sid():
        return session.setdefault("sid", uuid4().hex)

    def int_arg(name, default):
        raw = request.args.get(name)
        if raw is None:
            return default
        try:
            return int(raw)
        except ValueError:
            invalid(f"{name} 必须是整数", name)

    @api.before_request
    def same_origin():
        if request.method not in ("GET", "HEAD") and request.origin and request.origin != request.host_url.rstrip("/"):
            raise Problem(403, "ORIGIN_DENIED", "仅允许同源操作")

    @api.get("/health")
    def health():
        stats = documents.stats()
        return dict(status="ok", storage="ready", version=VERSION,
                    document_count=stats["document_count"],
                    chunk_count=stats["chunk_count"],
                    corpus_revision=stats["revision"])

    @api.get("/stats")
    def stats():
        return documents.stats()

    @api.route("/config", methods=["GET", "PATCH"])
    def configuration():
        return config.public(sid(), payload() if request.method == "PATCH" else None)

    @api.post("/config/models")
    def models():
        return config.probe(sid(), payload(), models=True)

    @api.post("/config/test")
    def test_connection():
        return config.probe(sid(), payload())

    @api.post("/ingest")
    def ingest():
        files = list(request.files.items(multi=True))
        if len(files) != 1 or files[0][0] != "file" or request.form or not files[0][1].filename:
            invalid("每次请选择一个文件", "file")
        file = files[0][1]
        result = documents.ingest(file.filename, file.stream)
        return result, 200 if result.get("duplicate") else 201

    @api.get("/documents")
    def listing():
        return dict(documents=documents.list_documents())

    @api.get("/documents/<doc_id>")
    def detail(doc_id):
        return documents.detail(doc_id, offset=int_arg("offset", 0),
                                limit=int_arg("limit", 20))

    @api.delete("/documents/<doc_id>")
    def delete(doc_id):
        return documents.delete(doc_id)

    @api.post("/query")
    def query():
        return queries.query(payload(), config.resolve(sid()))

    @api.post("/agent/stream")
    def agent_stream():
        if agent is None:
            raise Problem(503, "AGENT_UNAVAILABLE", "Agent 服务不可用")
        data = payload()
        validate_agent(data)  # 先校验再进入流式响应，错误走统一 JSON 契约
        stream = agent.stream(data, config.resolve(sid()))
        return Response(stream, mimetype="text/event-stream", headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        })

    return api
