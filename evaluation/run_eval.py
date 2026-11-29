import math
import sys
import time

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from nexus.chunking import chunk_pages
from nexus.main import create_app
from nexus.models import Base, Chunk, Document, User
from nexus.search.embedding import embed, serialize
from nexus.search.service import SearchService
from nexus.security import hash_password

from evaluation.corpus import build_corpus
from evaluation.metrics import mrr_at_k, ndcg_at_k, recall_at_k
from evaluation.qrels import build_qrels
from evaluation.queries import build_queries


ChunkKey = tuple[str, int]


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
        for chunk in chunk_pages([(1, doc.text)], max_words=400):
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
    session.add(
        User(
            username="eval-admin",
            password_hash=hash_password("parola-eval-123"),
            role="admin",
        )
    )
    session.commit()
    return session


def all_chunk_keys(session) -> list[tuple[str, int, str]]:
    rows = session.execute(
        select(Chunk, Document).join(Document, Chunk.doc_id == Document.id)
    ).all()
    return [(document.title, chunk.seq, chunk.text) for chunk, document in rows]


def _p95(latencies_ms: list[float]) -> float:
    ordered = sorted(latencies_ms)
    index = max(math.ceil(len(ordered) * 0.95) - 1, 0)
    return ordered[index]


def _ranking_keys(candidates, ranking) -> list[ChunkKey]:
    return [(candidates[position].title, candidates[position].seq) for position in ranking]


def run_evaluation() -> dict:
    session = build_session()
    service = SearchService(session)
    queries = build_queries()
    chunks = all_chunk_keys(session)
    qrels = build_qrels(queries, chunks)

    def bm25_keys(query):
        candidates, bm25, _, _ = service.rank_all(query.text, "admin")
        return _ranking_keys(candidates, bm25)

    def dense_keys(query):
        candidates, _, dense, _ = service.rank_all(query.text, "admin")
        return _ranking_keys(candidates, dense)

    def hybrid_keys(query):
        candidates, _, _, fused = service.rank_all(query.text, "admin")
        return _ranking_keys(candidates, [position for position, _ in fused])

    def evaluate(ranking_fn) -> tuple[float, float, float]:
        recalls, mrrs, ndcgs = [], [], []
        for query in queries:
            keys = ranking_fn(query)
            relevant = qrels.relevant[query.text]
            total_relevant = len(relevant)
            recall_flags = [key in relevant for key in keys[:5]]
            rank_flags = [key in relevant for key in keys[:10]]
            recall_pad = recall_flags + [False] * (min(total_relevant, 5) - len(recall_flags))
            rank_pad = rank_flags + [False] * (min(total_relevant, 10) - len(rank_flags))
            recalls.append(recall_at_k(recall_pad, 5, total_relevant=total_relevant))
            mrrs.append(mrr_at_k(rank_pad, 10))
            ndcgs.append(ndcg_at_k(rank_pad, 10, total_relevant=total_relevant))
        return (
            sum(recalls) / len(recalls),
            sum(mrrs) / len(mrrs),
            sum(ndcgs) / len(ndcgs),
        )

    results = {
        "BM25": evaluate(bm25_keys),
        "Yoğun Vektor": evaluate(dense_keys),
        "Hibrit (RRF)": evaluate(hybrid_keys),
    }

    service_latencies = []
    for query in queries:
        start = time.perf_counter()
        service.search(query.text, "admin", top_k=5)
        service_latencies.append((time.perf_counter() - start) * 1000)

    app = create_app(initialize_db=False)
    from nexus.database import get_db

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    login_response = client.post(
        "/api/v1/auth/login",
        json={"username": "eval-admin", "password": "parola-eval-123"},
    )
    token = login_response.json()["access_token"]
    http_latencies = []
    for query in queries:
        start = time.perf_counter()
        response = client.post(
            "/api/v1/query",
            headers={"Authorization": f"Bearer {token}"},
            json={"query": query.text, "top_k": 5},
        )
        elapsed = (time.perf_counter() - start) * 1000
        assert response.status_code == 200, response.text
        http_latencies.append(elapsed)

    return {
        "document_count": len(build_corpus()),
        "query_count": len(queries),
        "chunk_count": len(chunks),
        "results": results,
        "service_p95_ms": _p95(service_latencies),
        "http_p95_ms": _p95(http_latencies),
    }


def main() -> int:
    evaluation = run_evaluation()
    print("== NX-S1-002 Degerlendirme Sonuclari (qrels tabanli) ==")
    print(
        f"Belge sayisi: {evaluation['document_count']}  |  "
        f"Sorgu sayisi: {evaluation['query_count']}  |  "
        f"Parca sayisi: {evaluation['chunk_count']}"
    )
    print()
    print("| Metrik | BM25 | Yogun Vektor | Hibrit (RRF) | Hedef (Hibrit) |")
    print("|---|---|---|---|---|")
    targets = ["0.80", "0.70", "0.75"]
    labels = ["Recall@5", "MRR@10", "nDCG@10"]
    for index, label in enumerate(labels):
        bm25_value = evaluation["results"]["BM25"][index]
        dense_value = evaluation["results"]["Yoğun Vektor"][index]
        hybrid_value = evaluation["results"]["Hibrit (RRF)"][index]
        print(
            f"| {label} | {bm25_value:.3f} | {dense_value:.3f} | {hybrid_value:.3f} "
            f"| >= {targets[index]} |"
        )
    print()
    print("| Gecikme | p95 | Hedef |")
    print("|---|---|---|")
    print(f"| Servis (arama + yanit) | {evaluation['service_p95_ms']:.1f} ms | <= 15000 ms |")
    print(f"| HTTP uctan uca (ASGI) | {evaluation['http_p95_ms']:.1f} ms | <= 15000 ms |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
