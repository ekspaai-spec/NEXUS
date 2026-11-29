from evaluation.run_eval import run_evaluation


def test_hybrid_search_meets_quality_targets():
    evaluation = run_evaluation()
    bm25_recall, bm25_mrr, bm25_ndcg = evaluation["results"]["BM25"]
    dense_recall, dense_mrr, dense_ndcg = evaluation["results"]["Yoğun Vektor"]
    hybrid_recall, hybrid_mrr, hybrid_ndcg = evaluation["results"]["Hibrit (RRF)"]

    assert hybrid_recall >= 0.80
    assert hybrid_mrr >= 0.70
    assert hybrid_ndcg >= 0.75
    assert evaluation["service_p95_ms"] <= 15000
    assert evaluation["http_p95_ms"] <= 15000

    assert hybrid_recall >= dense_recall
    assert hybrid_mrr >= dense_mrr
    assert hybrid_ndcg >= dense_ndcg
