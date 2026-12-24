"""本地混合检索：字符 n-gram TF-IDF 余弦与 BM25 融合。

两路分数互补：余弦看整体语义重合，BM25 对关键词命中与词频更敏感，
对短问题和术语查询更稳。再叠加标题命中与整句短语命中的小幅加成。
分数统一压到 0~1，排序确定性（同分按 chunk_id），便于调试与测试。
"""
import math
import re
from collections import Counter

STOP_PHRASES = (
    "请问", "什么是", "何为", "为什么", "怎么", "如何", "哪些", "什么",
    "区别", "差异", "不同", "比较", "对比", "请", "一下", "的", "吗", "呢",
)


def normalize(text):
    return re.sub(r"[^\w]+", "", text.casefold())


def grams(text):
    value = normalize(text)
    return Counter(value[i:i + n] for n in range(2, 5) for i in range(len(value) - n + 1))


def query_terms(question, topics=(), term=""):
    """提取可展示、可高亮的命中词：比较主题、定义词、英文词与中文长片段。"""
    terms = [t for t in topics if t]
    if term:
        terms.append(term)
    terms.extend(w.casefold() for w in re.findall(r"[A-Za-z][A-Za-z0-9_+-]{1,}", question))
    cleaned = normalize(question)
    for phrase in STOP_PHRASES:
        cleaned = cleaned.replace(phrase, " ")
    for piece in cleaned.split():
        if len(piece) >= 3:
            terms.append(piece)
        elif len(piece) == 2:
            terms.append(piece)
    seen, result = set(), []
    for item in sorted(terms, key=len, reverse=True):
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result[:8]


class HybridRetriever:
    """TF-IDF + BM25 混合检索器，接口与旧 TfidfRetriever 一致。"""

    def __init__(self, chunks):
        self.chunks = chunks
        self.counts = [grams((c["location"]["title"] or "") + c["text"]) for c in chunks]
        self.lengths = [sum(row.values()) for row in self.counts]
        self.avg_length = (sum(self.lengths) / len(self.lengths)) if self.lengths else 0
        df = Counter(term for row in self.counts for term in row)
        total = len(chunks)
        self.idf = {t: 1 + math.log((1 + total) / (1 + freq)) for t, freq in df.items()}
        self.bm25_idf = {
            t: math.log(1 + (total - freq + 0.5) / (freq + 0.5)) for t, freq in df.items()
        }
        self.vectors = [self.vector(row) for row in self.counts]
        self.bodies = [normalize(c["text"]) for c in chunks]
        self.titles = [normalize(c["location"]["title"] or "") for c in chunks]

    def vector(self, counts):
        weights = {t: (1 + math.log(n)) * self.idf[t] for t, n in counts.items() if t in self.idf}
        norm = math.sqrt(sum(v * v for v in weights.values())) or 1
        return {t: v / norm for t, v in weights.items()}

    def bm25(self, query_counts, index):
        if not self.avg_length:
            return 0.0
        k1, b = 1.5, 0.75
        length_norm = 1 - b + b * self.lengths[index] / self.avg_length
        score = 0.0
        for term in query_counts:
            freq = self.counts[index].get(term, 0)
            if freq:
                score += self.bm25_idf.get(term, 0) * freq * (k1 + 1) / (freq + k1 * length_norm)
        return score

    def search(self, question, k, topics, document_ids=None, min_score=0.0):
        query_counts = grams(question)
        target = self.vector(query_counts)
        definition = re.fullmatch(r"(?:请问)?(?:什么是|何为)(.+?)[？?。]*", question)
        term = normalize(definition[1]) if definition else ""
        phrase = normalize(question)
        terms = query_terms(question, topics, term)
        allowed = set(document_ids) if document_ids else None

        scores = []
        for index, chunk in enumerate(self.chunks):
            if allowed is not None and chunk["document_id"] not in allowed:
                continue
            body, title = self.bodies[index], self.titles[index]
            # 定义词未命中只降权不丢弃，避免释义型片段被误杀。
            term_miss = bool(term) and term not in body and term not in title
            if topics and not any(t in body for t in topics):
                continue
            cosine = sum(v * self.vectors[index].get(t, 0) for t, v in target.items())
            bm25_raw = self.bm25(query_counts, index)
            bm25 = bm25_raw / (bm25_raw + 6.0) if bm25_raw else 0.0
            score = (0.62 * cosine + 0.38 * bm25) * (0.55 if term_miss else 1.0)
            if title and any(t in title for t in terms):
                score += 0.05
            if term and term in title:
                score += 0.05
            if len(phrase) >= 4 and phrase in body:
                score += 0.08
            score = min(score, 1.0)
            topic_hit = any(t in body for t in topics)
            if score < min_score:
                continue
            if score >= 0.08 or cosine >= 0.08 or topic_hit or (
                    target and (term or phrase in body)):
                matched = [t for t in terms if t in body or t in title][:6]
                scores.append((score, chunk, body, matched))
        scores.sort(key=lambda row: (-row[0], row[1]["chunk_id"]))

        selected = set()
        for topic in topics:
            if len(selected) < k and not any(topic in scores[i][2] for i in selected):
                match = next((i for i, row in enumerate(scores) if topic in row[2]), None)
                if match is not None:
                    selected.add(match)
        for i in range(len(scores)):
            if len(selected) >= k:
                break
            selected.add(i)
        hits = [
            dict(scores[i][1], rank=rank, score=round(scores[i][0], 6),
                 matched_terms=scores[i][3])
            for rank, i in enumerate(sorted(selected), 1)
        ]
        missing = [t for t in topics if not any(t in scores[i][2] for i in selected)]
        limited = any(t in s[2] for t in missing for s in scores)
        return hits, missing, limited


# 旧名字保留为别名，外部引用与测试不需要改。
TfidfRetriever = HybridRetriever


class LocalExtractor:
    def generate(self, question, hits, settings):
        return "\n\n".join(f'{h["text"]} [{h["rank"]}]' for h in hits)
