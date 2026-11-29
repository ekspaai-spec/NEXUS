import hashlib
import json
import math

from .tokenizer import analyze


DIMENSIONS = 4096


def _hash_feature(feature: str) -> tuple[int, int]:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=16).digest()
    value = int.from_bytes(digest, "big")
    return value % DIMENSIONS, 1 if (value >> 128) & 1 else -1


def _features(text: str) -> list[str]:
    tokens = analyze(text)
    features = list(tokens)
    features.extend(f"{a}_{b}" for a, b in zip(tokens, tokens[1:]))
    for token in tokens:
        if len(token) >= 5:
            features.append("p_" + token[:4])
            features.append("p_" + token[:5])
    return features


def embed(text: str) -> list[float]:
    vector = [0.0] * DIMENSIONS
    counts: dict[int, float] = {}
    for feature in _features(text):
        index, sign = _hash_feature(feature)
        counts[index] = counts.get(index, 0.0) + sign
    for index, count in counts.items():
        vector[index] = (1.0 + math.log(abs(count))) * (1 if count > 0 else -1)
    norm = math.sqrt(sum(value * value for value in vector))
    if norm > 0:
        vector = [value / norm for value in vector]
    return vector


def serialize(vector: list[float]) -> str:
    return json.dumps(vector)


def deserialize(raw: str | None) -> list[float]:
    if not raw:
        return []
    return json.loads(raw)


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class HashedTfIdfVectorizer:
    def __init__(self) -> None:
        self.idf: dict[int, float] = {}
        self.corpus_size = 0

    def fit(self, texts: list[str]) -> None:
        document_frequency: dict[int, int] = {}
        for text in texts:
            indices = {_hash_feature(feature)[0] for feature in _features(text)}
            for index in indices:
                document_frequency[index] = document_frequency.get(index, 0) + 1
        self.corpus_size = len(texts)
        self.idf = {
            index: math.log((self.corpus_size + 1) / (frequency + 1)) + 1.0
            for index, frequency in document_frequency.items()
        }

    def transform(self, text: str) -> list[float]:
        signed_counts: dict[int, float] = {}
        for feature in _features(text):
            index, sign = _hash_feature(feature)
            signed_counts[index] = signed_counts.get(index, 0.0) + sign
        default_idf = math.log(self.corpus_size + 1) + 1.0 if self.corpus_size else 1.0
        vector = [0.0] * DIMENSIONS
        for index, count in signed_counts.items():
            idf = self.idf.get(index, default_idf)
            vector[index] = (1.0 + math.log(abs(count))) * (1.0 if count > 0 else -1.0) * idf
        norm = math.sqrt(sum(value * value for value in vector))
        if norm > 0:
            vector = [value / norm for value in vector]
        return vector
