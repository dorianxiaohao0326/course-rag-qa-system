import json
import os
from pathlib import Path
from time import monotonic
from threading import Lock

from ..domain import Problem, invalid
from ..adapters import openai


class ConfigService:
    """Only the public view may leave the server."""

    def __init__(self, env, persist_path=None):
        self.persist_path = Path(persist_path) if persist_path else None
        self.defaults = dict(mode="local", model=env.get("LLM_MODEL") or None,
                             base_url=openai.base_url(env.get("LLM_BASE_URL") or "https://api.openai.com/v1"),
                             api_key=env.get("LLM_API_KEY") or None)
        self.sessions = {}
        self.lock = Lock()
        if self.persist_path and self.persist_path.exists():
            try:
                saved = json.loads(self.persist_path.read_text())
                if isinstance(saved, dict) and saved.get("api_key"):
                    self.defaults.update({k: saved[k] for k in
                                          ("mode", "model", "base_url", "api_key") if k in saved})
                    self.defaults["base_url"] = openai.base_url(self.defaults["base_url"])
            except (ValueError, OSError, Problem):
                pass

    def resolve(self, sid, patch=None, *, preview=False):
        with self.lock:
            now = monotonic()
            self.sessions = {s: v for s, v in self.sessions.items() if v[0] > now}
            settings = self.sessions.get(sid, (0, self.defaults))[1].copy()
            if patch is not None:
                if not patch or patch.keys() - {"api_key", "base_url", "model", "consent", "mode"}:
                    invalid()
                if patch.get("mode", "local") not in ("local", "online") or type(patch.get("consent", False)) is not bool:
                    invalid()
                before = settings["base_url"]
                for key in ("base_url", "model", "api_key"):
                    if key not in patch:
                        continue
                    value = patch[key]
                    if value is not None and (not isinstance(value, str) or not value.strip()):
                        invalid("请填写有效配置", key)
                    settings[key] = self.defaults[key] if value is None else value.strip()
                settings["base_url"] = openai.base_url(settings["base_url"])
                if settings["base_url"] != before and not patch.get("api_key"):
                    settings["api_key"] = self.defaults["api_key"] if patch.get("base_url", "") is None else None
                if settings["base_url"] != self.defaults["base_url"] and patch.get("api_key", "") is None:
                    settings["api_key"] = None
                if settings["api_key"] and not all(32 < ord(c) < 127 for c in settings["api_key"]):
                    invalid("请检查密钥格式", "api_key")
                settings["mode"] = patch.get("mode", "local")
                if preview or settings["mode"] == "online":
                    if not patch.get("consent") or not settings["api_key"]:
                        raise Problem(409, "CONFIG_INCOMPLETE", "请确认服务地址并填写该地址对应的密钥")
                    if not preview and not settings["model"]:
                        raise Problem(409, "CONFIG_INCOMPLETE", "请填写模型名称")
            if not preview:
                self.sessions[sid] = (now + 3600, settings)
                if patch is not None and self.persist_path:
                    # 单用户部署：配置持久化到服务器本地文件（0600），重启不丢。
                    self.persist_path.parent.mkdir(parents=True, exist_ok=True)
                    tmp = self.persist_path.with_suffix(".tmp")
                    tmp.write_text(json.dumps({k: settings[k] for k in
                                               ("mode", "model", "base_url", "api_key")}))
                    os.chmod(tmp, 0o600)
                    tmp.replace(self.persist_path)
            return settings

    def public(self, sid, patch=None):
        s = self.resolve(sid, patch)
        return dict(mode=s["mode"], base_url=s["base_url"], model=s["model"],
                    has_api_key=bool(s["api_key"]), online_available=bool(s["api_key"] and s["model"]))

    def probe(self, sid, patch, models=False):
        settings = self.resolve(sid, patch, preview=True)
        if models:
            return dict(models=openai.list_models(settings))
        if not settings["model"]:
            invalid("请先选择或输入模型", "model")
        start = monotonic()
        openai.complete(settings, [{"role": "user", "content": "Reply only OK."}])
        return dict(ok=True, model=settings["model"], latency_ms=round(1000*(monotonic()-start)))
