import re
from threading import Lock

from ..adapters import openai
from ..adapters.retrieval import LocalExtractor, TfidfRetriever, normalize
from ..domain import Problem, invalid


def compare_topics(question):
    q = question.strip(" ？?。")
    if not re.search("比较|对比|区别|不同|差异|异同|区别在哪", q):
        return []
    q = re.sub(r"^(请问|请|比较|对比|一下|简述|分析|\s)+", "", q)
    parts = re.split("与|和|及|、", q, maxsplit=1)
    if len(parts) != 2:
        return []
    parts[1] = re.split("在|有何|有什么|有哪|有什么不同|怎么|如何|的|区别|差异|异同", parts[1])[0]
    terms = [normalize(p) for p in parts]
    return terms if all(len(p) >= 2 for p in terms) else []


class QueryService:
    def __init__(self, repo, retriever=TfidfRetriever, generator=None):
        self.repo, self.retriever = repo, retriever
        self.generator = generator or LocalExtractor()
        self.lock = Lock()
        self.revision = self.index = None

    def query(self, data, settings):
        if data.keys() - {"question", "top_k", "task"}:
            invalid()
        question, k, task = data.get("question"), data.get("top_k", 3), data.get("task", "answer")
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
            invalid("请输入 1 至 500 个字符的问题", "question", "INVALID_QUESTION")
        if type(k) is not int or not 1 <= k <= 10:
            invalid("top_k 必须是 1 至 10 的整数", "top_k", "INVALID_TOP_K")
        if task not in ("answer", "search"):
            invalid("请选择检索或问答", "task")
        question = question.strip()
        with self.lock:
            revision, chunks = self.repo.snapshot(self.revision)
            if chunks is not None:
                try:
                    self.index = self.retriever(chunks)
                except Exception as exc:
                    raise Problem(503, "INDEX_UNAVAILABLE", "检索索引构建失败") from exc
                self.revision = revision
            index = self.index
        hits, missing, limited = index.search(question, k, compare_topics(question))
        reason = None if hits else ("NO_MATCH" if index.chunks else "EMPTY_LIBRARY")
        result = dict(status="searched", mode_used="none", answer=None, hits=hits, citations=[], reason=reason)
        if task == "answer":
            if not hits:
                message = "知识库为空，请先导入课程资料。" if not index.chunks else "课程资料中没有足够的证据，请调整问题或补充资料。"
                result.update(status="refused", answer=message)
            else:
                answer = self.generator.generate(question, hits, settings)
                if missing:
                    reason = "K_TOO_SMALL" if limited else "MISSING_EVIDENCE"
                    hint = "请调大 Top-K。" if limited else "请补充相应资料。"
                    answer = f"缺少「{'、'.join(missing)}」的依据，无法完整比较。{hint}\n\n" + answer
                result.update(status="partial" if missing else "answered", answer=answer,
                              mode_used="local", reason=reason,
                              citations=[dict(number=h["rank"], chunk_id=h["chunk_id"]) for h in hits])
                if not missing and settings.get("mode") == "online":
                    try:
                        answer, citations = openai.generate(question, hits, settings)
                        result.update(mode_used="online", answer=answer, citations=citations)
                    except Problem as exc:
                        result["reason"] = exc.error["code"]
        if self.repo.snapshot(revision)[0] != revision:
            raise Problem(409, "CORPUS_CHANGED", "资料已更新，请重新查询")
        return result
