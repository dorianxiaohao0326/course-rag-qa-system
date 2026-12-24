import os
import secrets
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from werkzeug.exceptions import HTTPException

from .domain import Problem
from .repositories import SQLiteRepository
from .routes import api_routes
from .services.agent import AgentService
from .services.config import ConfigService
from .services.documents import DocumentService
from .services.query import QueryService

ROOT = Path(__file__).resolve().parents[2]


def create_app(db_path=None):
    load_dotenv(ROOT / "backend/.env")
    app = Flask(__name__, static_folder=str(ROOT / "frontend/dist"), static_url_path="")
    app.config.update(SECRET_KEY=secrets.token_bytes(32), SESSION_COOKIE_SAMESITE="Strict",
                      SESSION_COOKIE_HTTPONLY=True, MAX_CONTENT_LENGTH=21_000_000)
    repo = SQLiteRepository(Path(db_path) if db_path else ROOT / "data/index/course.sqlite3")
    queries = QueryService(repo)
    app.register_blueprint(api_routes(
        DocumentService(repo), queries, ConfigService(os.environ, repo.path.parent / 'config.json'),
        AgentService(repo, queries)))

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    @app.errorhandler(Exception)
    def error(exc):
        if isinstance(exc, Problem):
            return dict(error=exc.error), exc.status
        if isinstance(exc, sqlite3.Error):
            return error(Problem(503, "STORAGE_UNAVAILABLE", "数据库暂时不可用"))
        if isinstance(exc, HTTPException):
            if exc.code == 413:
                return error(Problem(413, "FILE_TOO_LARGE", "文件不能超过 20 MB", "file"))
            return error(Problem(exc.code, "INVALID_REQUEST", "请检查请求路径和方法"))
        return error(Problem(500, "INTERNAL_ERROR", "服务异常，请稍后重试"))

    return app
