import math

from .tokenizer import analyze


class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.doc_ids: list[int] = []
        self.doc_lens: list[int] = []
        self.term_freqs: list[dict[str, int]] = []
        self.doc_freq: dict[str, int] = {}
        self.avg_len: float = 0.0

    def add(self, doc_id: int, text: str) -> None:
        tokens = analyze(text)
        freqs: dict[str, int] = {}
        for token in tokens:
            freqs[token] = freqs.get(token, 0) + 1
        self.doc_ids.append(doc_id)
        self.doc_lens.append(len(tokens))
        self.term_freqs.append(freqs)
        for term in freqs:
            self.doc_freq[term] = self.doc_freq.get(term, 0) + 1

    def finalize(self) -> None:
        self.avg_len = sum(self.doc_lens) / max(len(self.doc_lens), 1)

    def idf(self, term: str) -> float:
        n = len(self.doc_ids)
        df = self.doc_freq.get(term, 0)
        return math.log((n - df + 0.5) / (df + 0.5) + 1.0)

    def score(self, index: int, query_terms: list[str]) -> float:
        score = 0.0
        doc_len = self.doc_lens[index]
        freqs = self.term_freqs[index]
        for term in query_terms:
            tf = freqs.get(term, 0)
            if tf == 0:
                continue
            denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / self.avg_len)
            score += self.idf(term) * tf * (self.k1 + 1) / denominator
        return score

    def search(self, query: str, top_k: int = 10) -> list[tuple[int, float]]:
        query_terms = analyze(query)
        if not query_terms or not self.doc_ids:
            return []
        scores = [
            (self.score(index, query_terms), self.doc_ids[index])
            for index in range(len(self.doc_ids))
        ]
        scores = [item for item in scores if item[0] > 0]
        scores.sort(key=lambda item: (-item[0], item[1]))
        return scores[:top_k]

