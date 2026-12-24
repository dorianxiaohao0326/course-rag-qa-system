"""RAG 知识库 Agent：规划子查询、多路检索、覆盖检查、流式生成。

事件协议（SSE，data 为 JSON）：
- step    {id, label, detail, status}  Agent 执行步骤（规划/检索/阅读/生成）
- sources {hits, scoped, corpus_revision}  本轮采用的证据
- delta   {text}                       回答文本增量
- replace {text, reason}               在线生成失败或引用无效时回退本地回答
- done    {status, mode_used, reason, answer, citations, followups,
           elapsed_ms, corpus_revision, scoped}
- error   {code, message}

本地模式用确定性规划与抽取式回答，不依赖外部模型；
在线模式把证据交给模型流式生成，引用校验不通过则回退本地。
"""
import json
import re
from time import monotonic, sleep

from ..adapters import openai
from ..adapters.retrieval import normalize, query_terms
from ..domain import Problem, invalid
from .query import compare_topics

FOLLOWUP_HINTS = ("它", "这个", "那个", "上述", "上面", "刚才", "呢", "还有", "继续", "展开")


def event(name, data):
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def validate_agent(data):
    if data.keys() - {"question", "top_k", "document_ids", "history"}:
        invalid()
    question = data.get("question")
    k = data.get("top_k", 5)
    document_ids = data.get("document_ids")
    history = data.get("history", [])
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
        invalid("请输入 1 至 500 个字符的问题", "question", "INVALID_QUESTION")
    if type(k) is not int or not 1 <= k <= 10:
        invalid("top_k 必须是 1 至 10 的整数", "top_k", "INVALID_TOP_K")
    if document_ids is not None:
        if (not isinstance(document_ids, list) or len(document_ids) > 50
                or any(not isinstance(i, str) or not i.strip() for i in document_ids)):
            invalid("document_ids 必须是资料 ID 数组", "document_ids")
        document_ids = list(dict.fromkeys(document_ids)) or None
    if not isinstance(history, list) or len(history) > 12:
        invalid("history 必须是对话消息数组", "history")
    cleaned = []
    for item in history:
        if (not isinstance(item, dict) or item.get("role") not in ("user", "assistant")
                or not isinstance(item.get("content"), str)
                or not 1 <= len(item["content"].strip()) <= 4000):
            invalid("history 消息格式不正确", "history")
        cleaned.append(dict(role=item["role"], content=item["content"].strip()))
    return question.strip(), k, document_ids, cleaned


SYNONYMS = {
    "区别": "对比 不同", "作用": "用途 功能", "步骤": "流程 顺序",
    "优点": "优势", "缺点": "不足 局限", "为什么": "原因 目的",
    "如何": "方法 方式", "什么是": "定义 概念",
}


def rewrite_query(question):
    """去掉疑问词并展开同义词，得到更适合检索的改写查询。"""
    cleaned = re.sub(r"(请问|什么是|是什么|有哪些|怎么|如何|为什么|吗|呢|？|\?)", " ", question)
    expansions = [v for k, v in SYNONYMS.items() if k in question]
    rewritten = " ".join((cleaned + " " + " ".join(expansions)).split())
    return rewritten if rewritten and normalize(rewritten) != normalize(question) else ""


def plan_subqueries(question, history):
    """把问题拆成多路检索子查询：原问题、比较主题、关键词、上下文补全。"""
    topics = compare_topics(question)
    subqueries = [question]
    subqueries.extend(topics)
    terms = query_terms(question, topics)
    if terms:
        subqueries.append(" ".join(terms[:4]))
    rewritten = rewrite_query(question)
    if rewritten:
        subqueries.append(rewritten)
    previous = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
    contextual = bool(previous) and (
        len(question) <= 12 or any(hint in question for hint in FOLLOWUP_HINTS))
    if contextual:
        subqueries.append(previous + " " + question)
    seen, result = set(), []
    for item in subqueries:
        key = normalize(item)
        if key and key not in seen:
            seen.add(key)
            result.append(item)
    return result[:6], topics, contextual


def followups(question, hits, topics):
    suggestions = []
    titles = []
    for hit in hits:
        title = hit["location"].get("title")
        if title and title not in titles:
            titles.append(title)
    for title in titles[:2]:
        suggestions.append(f"展开讲讲「{title}」")
    if len(topics) == 2:
        suggestions.append(f"{topics[0]}和{topics[1]}分别适用于什么场景？")
    if hits:
        suggestions.append("举个例子说明上面的结论")
    return list(dict.fromkeys(suggestions))[:3]


def local_answer(question, hits, missing):
    parts = []
    if missing:
        parts.append(f"缺少「{'、'.join(missing)}」的依据，无法完整比较，请补充相应资料。")
    parts.extend(f'{h["text"]} [{h["rank"]}]' for h in hits)
    return "\n\n".join(parts)


def verify_answer(text):
    """引用覆盖自检：统计带引用标记的句子占比。"""
    sentences = [x.strip() for x in re.split(r"\n{2,}", text) if len(x.strip()) > 6]
    if not sentences:
        return dict(cited=0, total=0, coverage=1.0, ok=True)
    cited = sum(1 for x in sentences if re.search(r"\[[0-9]+\]", x))
    coverage = round(cited / len(sentences), 3)
    return dict(cited=cited, total=len(sentences), coverage=coverage, ok=coverage >= 0.4)


def answer_chunks(text):
    """本地回答按短语切分逐段输出，形成平滑的流式打字效果。"""
    pieces = re.findall(r"[^。！？；，、\n]+[。！？；，、]?|\n+", text)
    chunks = []
    for piece in pieces:
        while len(piece) > 18:
            chunks.append(piece[:18])
            piece = piece[18:]
        if piece:
            chunks.append(piece)
    return chunks or [text]


class AgentService:
    def __init__(self, repo, queries):
        self.repo = repo
        self.queries = queries

    def _retrieve(self, index, subqueries, topics, k, document_ids):
        merged = {}
        tool_stats = []
        for subquery in subqueries:
            tool_started = monotonic()
            hits, _, _ = index.search(
                subquery, max(k, 5), topics if subquery == subqueries[0] else [],
                document_ids=document_ids)
            tool_stats.append(dict(
                name="search", query=subquery, count=len(hits),
                elapsed_ms=round(1000 * (monotonic() - tool_started))))
            for hit in hits:
                current = merged.get(hit["chunk_id"])
                if current is None:
                    merged[hit["chunk_id"]] = dict(hit, _bonus=0.0)
                else:
                    current["score"] = max(current["score"], hit["score"])
                    current["_bonus"] += 0.03
                    current["matched_terms"] = list(dict.fromkeys(
                        current.get("matched_terms", []) + hit.get("matched_terms", [])))[:6]
        for hit in merged.values():
            signals = []
            if hit.pop("_bonus") > 0:
                signals.append("多路召回")
                hit["score"] = min(1.0, hit["score"] + 0.03)
            title = hit["location"].get("title") or ""
            if title and any(t in title for t in query_terms(subqueries[0], topics)):
                signals.append("标题命中")
                hit["score"] = min(1.0, hit["score"] + 0.04)
            if re.search(r"(是指|定义为|称为|是一种)", hit["text"]):
                signals.append("定义句")
            if len(hit["text"]) < 40:
                hit["score"] *= 0.92
            hit["signals"] = signals
        ranked = sorted(merged.values(), key=lambda h: (-h["score"], h["chunk_id"]))
        # 比较问题保证两侧都有证据进入最终集合。
        selected = []
        for topic in topics:
            match = next((h for h in ranked
                          if topic in normalize(h["text"]) and h not in selected), None)
            if match:
                selected.append(match)
        seen_titles = {(h["document_id"], h["location"].get("title")) for h in selected}
        for hit in ranked:
            if len(selected) >= k:
                break
            if hit in selected:
                continue
            key = (hit["document_id"], hit["location"].get("title"))
            # 同一小节最多两条，保证证据多样性；名额不足时再放宽。
            if key in seen_titles and sum(
                    1 for h in selected
                    if (h["document_id"], h["location"].get("title")) == key) >= 2:
                continue
            selected.append(hit)
            seen_titles.add(key)
        for hit in ranked:
            if len(selected) >= k:
                break
            if hit not in selected:
                selected.append(hit)
        selected.sort(key=lambda h: -h["score"])
        for rank, hit in enumerate(selected, 1):
            hit["rank"] = rank
            hit["score"] = round(min(hit["score"], 1.0), 6)
        missing = [t for t in topics
                   if not any(t in normalize(h["text"]) for h in selected)]
        return selected, missing, tool_stats

    def stream(self, data, settings):
        try:
            yield from self._stream(data, settings)
        except Problem as exc:
            yield event("error", dict(code=exc.error["code"], message=exc.error["message"]))
        except Exception:
            yield event("error", dict(code="INTERNAL_ERROR", message="服务异常，请稍后重试"))

    def _stream(self, data, settings):
        started = monotonic()
        question, k, document_ids, history = validate_agent(data)
        subqueries, topics, contextual = plan_subqueries(question, history)
        yield event("step", dict(
            id="plan", label="理解问题并规划检索", status="done",
            detail=("结合上一轮上下文，" if contextual else "")
                   + f"拆成 {len(subqueries)} 路子查询"))
        revision, index = self.queries.index()
        yield event("step", dict(
            id="search", label="在知识库中检索", status="running",
            detail="；".join(subqueries)))
        hits, missing, tool_stats = self._retrieve(index, subqueries, topics, k, document_ids)
        seen_queries = set()
        for stat in tool_stats:
            if stat["query"] in seen_queries:
                continue
            seen_queries.add(stat["query"])
            yield event("tool", stat)
        yield event("step", dict(
            id="search", label="在知识库中检索", status="done",
            detail=f"召回 {len(hits)} 条证据"
                   + (f"，缺少「{'、'.join(missing)}」" if missing else "")))
        yield event("sources", dict(
            hits=hits, scoped=document_ids is not None, corpus_revision=revision))

        if not hits:
            answer = ("知识库为空，请先导入课程资料。" if not index.chunks
                      else "课程资料中没有足够的证据，请调整问题或补充资料。")
            yield event("delta", dict(text=answer))
            yield event("done", dict(
                status="refused", mode_used="none", reason="EMPTY_LIBRARY" if not index.chunks else "NO_MATCH",
                answer=answer, citations=[], followups=[],
                elapsed_ms=round(1000 * (monotonic() - started)),
                corpus_revision=revision, scoped=document_ids is not None))
            return

        yield event("step", dict(
            id="read", label="阅读证据并核对引用", status="done",
            detail="、".join(dict.fromkeys(h["filename"] for h in hits))))
        yield event("step", dict(
            id="generate", label="生成回答", status="running",
            detail="在线模型流式生成" if settings.get("mode") == "online" and not missing
                   else "本地抽取式生成"))

        fallback = local_answer(question, hits, missing)
        answer, mode_used, reason = fallback, "local", None
        citations = [dict(number=h["rank"], chunk_id=h["chunk_id"]) for h in hits]
        if settings.get("mode") == "online" and not missing:
            streamed = ""
            try:
                for delta in openai.stream_generate(question, hits, settings, history):
                    streamed += delta
                    yield event("delta", dict(text=delta))
                checked = openai.validate_citations(streamed, hits) if streamed.strip() else None
                if checked and not verify_answer(streamed)["ok"]:
                    checked = None
                    reason = "LOW_CITATION_COVERAGE"
                    yield event("replace", dict(text=fallback, reason=reason))
                elif checked:
                    answer, mode_used, citations = streamed.strip(), "online", checked
                else:
                    reason = "INVALID_CITATION"
                    yield event("replace", dict(text=fallback, reason=reason))
            except Problem as exc:
                reason = exc.error["code"]
                yield event("replace", dict(text=fallback, reason=reason))
        else:
            for piece in answer_chunks(fallback):
                yield event("delta", dict(text=piece))
                sleep(0.02)

        if self.repo.snapshot(revision)[0] != revision:
            yield event("error", dict(code="CORPUS_CHANGED", message="资料已更新，请重新提问"))
            return
        yield event("step", dict(id="generate", label="生成回答", status="done", detail=""))
        verification = verify_answer(answer)
        yield event("step", dict(
            id="verify", label="自检引用覆盖", status="done",
            detail=f"{verification['cited']}/{verification['total']} 段带引用"))
        yield event("done", dict(
            status="partial" if missing else "answered",
            mode_used=mode_used,
            reason=reason or ("MISSING_EVIDENCE" if missing else None),
            answer=answer, citations=citations,
            followups=followups(question, hits, topics), verification=verification,
            elapsed_ms=round(1000 * (monotonic() - started)),
            corpus_revision=revision, scoped=document_ids is not None))
