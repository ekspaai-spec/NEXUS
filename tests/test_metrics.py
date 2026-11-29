from evaluation.metrics import mrr_at_k, ndcg_at_k, recall_at_k


def test_recall_at_5_uses_all_relevant_labels():
    relevance = [True, False, False, False, False]
    assert recall_at_k(relevance, 5, total_relevant=3) == 1 / 3


def test_recall_at_5_full_hit():
    relevance = [True, True, False, False, False]
    assert recall_at_k(relevance, 5, total_relevant=2) == 1.0


def test_ndcg_ideal_uses_all_relevant_labels():
    relevance = [True, False, False, False, False]
    score = ndcg_at_k(relevance, 10, total_relevant=3)
    assert score < 0.5


def test_ndcg_perfect_ranking_all_relevant():
    relevance = [True, True, True]
    assert ndcg_at_k(relevance, 10, total_relevant=3) == 1.0


def test_mrr_at_10():
    relevance = [False, False, True]
    assert mrr_at_k(relevance, 10) == 1 / 3
