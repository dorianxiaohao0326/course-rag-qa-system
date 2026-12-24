from uuid import uuid4

from flask import Blueprint, request, session

from .domain import Problem, invalid


def api_routes(documents, queries, config):
    api = Blueprint("api", __name__, url_prefix="/api")

    def payload():
        value = request.get_json(silent=True)
        if not isinstance(value, dict):
            invalid("请提交 JSON 对象")
        return value

    def sid():
        return session.setdefault("sid", uuid4().hex)

    @api.before_request
    def same_origin():
        if request.method not in ("GET", "HEAD") and request.origin and request.origin != request.host_url.rstrip("/"):
            raise Problem(403, "ORIGIN_DENIED", "仅允许同源操作")

    @api.get("/health")
    def health():
        return dict(status="ok", storage="ready", document_count=len(documents.list_documents()))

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
        return documents.ingest(file.filename, file.stream), 201

    @api.get("/documents")
    def listing():
        return dict(documents=documents.list_documents())

    @api.delete("/documents/<doc_id>")
    def delete(doc_id):
        return documents.delete(doc_id)

    @api.post("/query")
    def query():
        return queries.query(payload(), config.resolve(sid()))

    return api
