from time import monotonic
from threading import Lock

from ..domain import Problem, invalid



class ConfigService:
    """Only the public view may leave the server."""

    def __init__(self, env):
        self.defaults = dict(mode="local", model=env.get("LLM_MODEL") or None,
                             base_url=env.get("LLM_BASE_URL") or "https://api.openai.com/v1",
                             api_key=env.get("LLM_API_KEY") or None)
        self.sessions = {}
        self.lock = Lock()

    def resolve(self, sid, patch=None):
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
                if settings["base_url"] != before:
                    invalid("仅允许后端配置的服务地址", "base_url")
                if patch.get("mode") == "online":
                    raise Problem(409, "CONFIG_INCOMPLETE", "当前版本仅启用本地问答")
            self.sessions[sid] = (now + 3600, settings)
            return settings

    def public(self, sid, patch=None):
        s = self.resolve(sid, patch)
        return dict(mode=s["mode"], base_url=s["base_url"], model=s["model"],
                    has_api_key=bool(s["api_key"]), online_available=False)
