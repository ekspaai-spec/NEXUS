
RRF_K = 60


def reciprocal_rank_fusion(
    rankings: list[list[int]],
    top_k: int = 10,
    weights: list[float] | None = None,
) -> list[tuple[int, float]]:
    scores: dict[int, float] = {}
    channel_weights = weights if weights is not None else [1.0] * len(rankings)
    for ranking, weight in zip(rankings, channel_weights):
        for position, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + weight / (RRF_K + position)
    fused = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return fused[:top_k]
