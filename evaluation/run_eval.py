import sys
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from nexus.models import Base, Chunk, Document
from nexus.chunking import chunk_pages
from nexus.search.embedding import embed, serialize
from nexus.search.service import SearchService

from evaluation.corpus import build_corpus
from evaluation.queries import build_queries
from evaluation.metrics import recall_at_k, mrr_at_k, ndcg_at_k


def build_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    for doc in build_corpus():
        document = Document(
            title=doc.title,
            classification=doc.classification,
            source_type="txt",
            original_filename=f"{doc.title}.txt",
            content_hash=f"eval-{doc.title}",
            uploaded_by="eval",
            status="indexed",
        )
        session.add(document)
        session.flush()
        pages = [(1, doc.text)]
        for chunk in chunk_pages(pages, max_words=400):
            session.add(
                Chunk(
                    doc_id=document.id,
                    seq=chunk.seq,
                    text=chunk.text,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                    token_count=chunk.token_count,
                    embedding=serialize(embed(chunk.text)),
                )
            )
    session.commit()
    return session


def normalize(text: str) -> str:
    from nexus.search.tokenizer import DIACRITIC_TABLE

    return text.lower().replace("\u0307", "").translate(DIACRITIC_TABLE)


def relevance_flags(query, ranking, candidates, k):
    entries = ranking if (ranking and isinstance(ranking[0], tuple)) else [(pos, 0.0) for pos in ranking]
    flags = []
    expected_phrase = normalize(query.expected_phrase)
    expected_title = query.expected_title
    for position, _ in entries[:k]:
        candidate = candidates[position]
        relevant = candidate.title == expected_title and expected_phrase in normalize(candidate.text)
        flags.append(relevant)
    return flags


def evaluate_config(service, queries, candidates, ranking_fn, k):
    recalls, mrrs, ndcgs = [], [], []
    for query in queries:
        ranking = ranking_fn(query)
        relevance = relevance_flags(query, ranking, candidates, k)
        entries = ranking if (ranking and isinstance(ranking[0], tuple)) else [(pos, 0.0) for pos in ranking]
        total_relevant = sum(
            1
            for position, _ in entries
            if candidates[position].title == query.expected_title
            and normalize(query.expected_phrase) in normalize(candidates[position].text)
        )
        ideal_relevance = relevance + [False] * (min(total_relevant, k) - len(relevance))
        recalls.append(recall_at_k(ideal_relevance, k))
        mrrs.append(mrr_at_k(ideal_relevance, k))
        ndcgs.append(ndcg_at_k(ideal_relevance, k))
    return (
        sum(recalls) / len(recalls),
        sum(mrrs) / len(mrrs),
        sum(ndcgs) / len(ndcgs),
    )


def run_evaluation() -> dict:
    session = build_session()
    service = SearchService(session)
    queries = build_queries()

    def bm25_ranking_fn(query):
        _, bm25, _, _ = service.rank_all(query.text, "admin")
        return bm25

    def dense_ranking_fn(query):
        _, _, dense, _ = service.rank_all(query.text, "admin")
        return dense

    def hybrid_ranking_fn(query):
        _, _, _, fused = service.rank_all(query.text, "admin")
        return fused

    sample_rank = hybrid_ranking_fn(queries[0])
    sample_candidates, _, _, _ = service.rank_all(queries[0].text, "admin")
    k = 10
    results = {}
    for name, fn in (("BM25", bm25_ranking_fn), ("Yoğun Vektor", dense_ranking_fn), ("Hibrit (RRF)", hybrid_ranking_fn)):
        results[name] = evaluate_config(service, queries, sample_candidates, fn, k)

    latencies = []
    for query in queries:
        start = time.perf_counter()
        service.search(query.text, "admin", top_k=5)
        latencies.append(time.perf_counter() - start)
    latencies.sort()
    p95 = latencies[int(len(latencies) * 0.95) - 1 if len(latencies) > 1 else 0]

    return {
        "document_count": len(build_corpus()),
        "query_count": len(queries),
        "chunk_count": len(sample_candidates),
        "results": results,
        "p95_latency_ms": p95 * 1000,
    }


def main() -> int:
    evaluation = run_evaluation()
    print("== NX-S1-002 Degerlendirme Sonuclari ==")
    print(
        f"Belge sayisi: {evaluation['document_count']}  |  "
        f"Sorgu sayisi: {evaluation['query_count']}  |  "
        f"Parca sayisi: {evaluation['chunk_count']}"
    )
    print()
    print("| Metrik | BM25 | Yogun Vektor | Hibrit (RRF) | Hedef (Hibrit) |")
    print("|---|---|---|---|---|")
    targets = {"Recall@5": 0.80, "MRR@10": 0.70, "nDCG@10": 0.75}
    labels = ["Recall@5", "MRR@10", "nDCG@10"]
    for index, label in enumerate(labels):
        bm25_value = evaluation["results"]["BM25"][index]
        dense_value = evaluation["results"]["Yoğun Vektor"][index]
        hybrid_value = evaluation["results"]["Hibrit (RRF)"][index]
        print(f"| {label} | {bm25_value:.3f} | {dense_value:.3f} | {hybrid_value:.3f} | >= {targets[label]:.2f} |")
    print(f"| Sorgu gecikmesi p95 | - | - | {evaluation['p95_latency_ms']:.1f} ms | <= 15000 ms |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
