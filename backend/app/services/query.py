import re
from threading import Lock
from time import monotonic

from ..adapters import openai
from ..adapters.retrieval import HybridRetriever, LocalExtractor, normalize
from ..domain import Problem, invalid


def compare_topics(question):
    q = question.strip(" ？?。")
    if not re.search("比较|对比|区别|不同|差异|异同|区别在哪", q):
        return []
    q = re.sub(r"^(请问|请|比较|对比|一下|简述|分析|什么是|何为|\s)+", "", q)
    parts = re.split("与|和|及|、", q, maxsplit=1)
    if len(parts) != 2:
        return []
    parts[1] = re.split("在|有何|有什么|有哪|有什么不同|怎么|如何|的|区别|差异|异同", parts[1])[0]
    terms = [normalize(p) for p in parts]
    return terms if all(len(p) >= 2 for p in terms) else []


def validate(data):
    """校验查询请求，返回 (question, top_k, task, document_ids, min_score)。"""
    if data.keys() - {"question", "top_k", "task", "document_ids", "min_score"}:
        invalid()
    question = data.get("question")
    k = data.get("top_k", 3)
    task = data.get("task", "answer")
    document_ids = data.get("document_ids")
    min_score = data.get("min_score", 0)
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
        invalid("请输入 1 至 500 个字符的问题", "question", "INVALID_QUESTION")
    if type(k) is not int or not 1 <= k <= 10:
        invalid("top_k 必须是 1 至 10 的整数", "top_k", "INVALID_TOP_K")
    if task not in ("answer", "search"):
        invalid("请选择检索或问答", "task")
    if document_ids is not None:
        if (not isinstance(document_ids, list) or len(document_ids) > 50
                or any(not isinstance(i, str) or not i.strip() for i in document_ids)):
            invalid("document_ids 必须是资料 ID 数组", "document_ids")
        document_ids = list(dict.fromkeys(document_ids)) or None
    if type(min_score) not in (int, float) or not 0 <= min_score <= 1:
        invalid("min_score 必须是 0 至 1 的数字", "min_score")
    return question.strip(), k, task, document_ids, float(min_score)


class QueryService:
    def __init__(self, repo, retriever=HybridRetriever, generator=None):
        self.repo, self.retriever = repo, retriever
        self.generator = generator or LocalExtractor()
        self.lock = Lock()
        self.revision = None
        self._cached_index = None

    def index(self):
        """返回 (语料版本, 检索索引)，索引按版本缓存重建。"""
        with self.lock:
            revision, chunks = self.repo.snapshot(self.revision)
            if chunks is not None:
                try:
                    self._cached_index = self.retriever(chunks)
                except Exception as exc:
                    raise Problem(503, "INDEX_UNAVAILABLE", "检索索引构建失败") from exc
                self.revision = revision
            return revision, self._cached_index

    def query(self, data, settings):
        started = monotonic()
        question, k, task, document_ids, min_score = validate(data)
        revision, index = self.index()
        hits, missing, limited = index.search(
            question, k, compare_topics(question),
            document_ids=document_ids, min_score=min_score)
        scoped = document_ids is not None
        reason = None if hits else ("NO_MATCH" if index.chunks else "EMPTY_LIBRARY")
        result = dict(status="searched", mode_used="none", answer=None, hits=hits,
                      citations=[], reason=reason)
        if task == "answer":
            if not hits:
                if not index.chunks:
                    message = "知识库为空，请先导入课程资料。"
                elif scoped:
                    message = "所选资料中没有足够的证据，请扩大资料范围或调整问题。"
                else:
                    message = "课程资料中没有足够的证据，请调整问题或补充资料。"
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
        result.update(
            elapsed_ms=round(1000 * (monotonic() - started)),
            corpus_revision=revision,
            scoped=scoped,
        )
        return result
