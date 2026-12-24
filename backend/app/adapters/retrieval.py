import math
import re
from collections import Counter


def normalize(text):
    return re.sub(r"[^\w]+", "", text.casefold())


def grams(text):
    value = normalize(text)
    return Counter(value[i:i+n] for n in range(2, 5) for i in range(len(value)-n+1))


class TfidfRetriever:
    def __init__(self, chunks):
        self.chunks = chunks
        counts = [grams((c["location"]["title"] or "") + c["text"]) for c in chunks]
        df = Counter(term for row in counts for term in row)
        self.idf = {t: 1 + math.log((1 + len(chunks))/(1 + freq)) for t, freq in df.items()}
        self.vectors = [self.vector(row) for row in counts]

    def vector(self, counts):
        weights = {t: (1 + math.log(n))*self.idf[t] for t, n in counts.items() if t in self.idf}
        norm = math.sqrt(sum(v*v for v in weights.values())) or 1
        return {t: v/norm for t, v in weights.items()}

    def search(self, question, k, topics):
        target = self.vector(grams(question))
        definition = re.fullmatch(r"(?:请问)?(?:什么是|何为)(.+?)[？?。]*", question)
        term = normalize(definition[1]) if definition else ""
        scores = []
        for chunk, vector in zip(self.chunks, self.vectors):
            score = sum(v*vector.get(t, 0) for t, v in target.items())
            body = normalize(chunk["text"])
            title = normalize(chunk["location"]["title"] or "")
            if term and term not in body and term not in title:
                continue
            if topics and not any(t in body for t in topics):
                continue
            if score >= 0.08 or any(t in body for t in topics) or (target and (term or normalize(question) in body)):
                scores.append((min(score, 1), chunk, body))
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
        hits = [dict(scores[i][1], rank=rank, score=round(scores[i][0], 6))
                for rank, i in enumerate(sorted(selected), 1)]
        missing = [t for t in topics if not any(t in scores[i][2] for i in selected)]
        limited = any(t in s[2] for t in missing for s in scores)
        return hits, missing, limited


class LocalExtractor:
    def generate(self, question, hits, settings):
        return "\n\n".join(f'{h["text"]} [{h["rank"]}]' for h in hits)
