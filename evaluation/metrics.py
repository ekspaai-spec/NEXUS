import math


def recall_at_k(relevance: list[bool], k: int, total_relevant: int | None = None) -> float:
    total_relevant = total_relevant if total_relevant is not None else sum(relevance)
    if total_relevant == 0:
        return 0.0
    hits = sum(1 for flag in relevance[:k] if flag)
    return hits / total_relevant


def mrr_at_k(relevance: list[bool], k: int) -> float:
    for position, flag in enumerate(relevance[:k], start=1):
        if flag:
            return 1.0 / position
    return 0.0


def ndcg_at_k(
    relevance: list[bool], k: int, total_relevant: int | None = None
) -> float:
    dcg = sum(
        1.0 / math.log2(position + 1)
        for position, flag in enumerate(relevance[:k], start=1)
        if flag
    )
    ideal_count = min(
        total_relevant if total_relevant is not None else sum(relevance), k
    )
    if ideal_count == 0:
        return 0.0
    idcg = sum(1.0 / math.log2(position + 1) for position in range(1, ideal_count + 1))
    return dcg / idcg
