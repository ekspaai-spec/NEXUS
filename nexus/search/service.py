import re
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..constants import ALLOWED_READ
from ..models import Chunk, Document
from .bm25 import BM25Index
from .embedding import HashedTfIdfVectorizer, cosine
from .rrf import reciprocal_rank_fusion
from .tokenizer import analyze


SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


@dataclass
class ChunkCandidate:
    chunk_id: str
    doc_id: str
    title: str
    seq: int
    text: str
    page_start: int
    page_end: int


class SearchService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _accessible_chunks(self, role: str) -> list[ChunkCandidate]:
        allowed = ALLOWED_READ[role]
        rows = self.db.execute(
            select(Chunk, Document)
            .join(Document, Chunk.doc_id == Document.id)
            .where(Document.deleted.is_(False), Document.classification.in_(allowed))
            .order_by(Chunk.doc_id, Chunk.seq)
        ).all()
        return [
            ChunkCandidate(
                chunk_id=chunk.id,
                doc_id=document.id,
                title=document.title,
                seq=chunk.seq,
                text=chunk.text,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
            )
            for chunk, document in rows
        ]

    def search(self, query: str, role: str, top_k: int = 5) -> dict:
        query_id = str(uuid.uuid4())
        candidates, _, _, fused = self.rank_all(query, role)
        if not fused:
            return {"query_id": query_id, "answer": "", "citations": [], "retrieved": []}

        retrieved = [
            {
                "chunk_id": candidates[position].chunk_id,
                "doc_id": candidates[position].doc_id,
                "score": round(score, 6),
                "page_start": candidates[position].page_start,
                "page_end": candidates[position].page_end,
            }
            for position, score in fused[:top_k]
        ]
        answer, citations = self._compose_answer(query, candidates, fused)
        return {
            "query_id": query_id,
            "answer": answer,
            "citations": citations,
            "retrieved": retrieved,
        }

    def rank_all(self, query: str, role: str) -> tuple[
        list[ChunkCandidate], list[int], list[int], list[tuple[int, float]]
    ]:
        candidates = self._accessible_chunks(role)
        if not candidates:
            return candidates, [], [], []
        bm25 = BM25Index()
        for position, candidate in enumerate(candidates):
            bm25.add(position, candidate.text)
        bm25.finalize()
        bm25_ranking = [doc_id for _, doc_id in bm25.search(query, top_k=len(candidates))]

        vectorizer = HashedTfIdfVectorizer()
        vectorizer.fit([candidate.text for candidate in candidates])
        query_vector = vectorizer.transform(query)
        dense_scores = []
        for position, candidate in enumerate(candidates):
            similarity = cosine(query_vector, vectorizer.transform(candidate.text))
            if similarity > 0:
                dense_scores.append((similarity, position))
        dense_scores.sort(key=lambda item: (-item[0], item[1]))
        dense_ranking = [position for _, position in dense_scores]
        fused = reciprocal_rank_fusion(
            [bm25_ranking, dense_ranking],
            top_k=len(candidates),
            weights=[1.0, 0.5],
        )
        return candidates, bm25_ranking, dense_ranking, fused

    def _compose_answer(self, query: str, candidates: list[ChunkCandidate], fused: list[tuple[int, float]]) -> tuple[str, list[dict]]:
        query_terms = set(analyze(query))
        scored_sentences: list[tuple[int, int, str]] = []
        for position, _ in fused[:3]:
            for sentence in SENTENCE_SPLIT.split(candidates[position].text):
                overlap = len(query_terms & set(analyze(sentence)))
                if overlap > 0:
                    scored_sentences.append((overlap, position, sentence.strip()))
        if not scored_sentences:
            best = candidates[fused[0][0]]
            scored_sentences = [
                (0, fused[0][0], sentence.strip())
                for sentence in SENTENCE_SPLIT.split(best.text)[:2]
                if sentence.strip()
            ]
        scored_sentences.sort(key=lambda item: (-item[0], item[1]))
        selected = scored_sentences[:3]

        citations: list[dict] = []
        seen_positions: set[int] = set()
        for _, position, _ in selected:
            if position in seen_positions:
                continue
            seen_positions.add(position)
            candidate = candidates[position]
            citations.append(
                {
                    "doc_id": candidate.doc_id,
                    "chunk_id": candidate.chunk_id,
                    "page_start": candidate.page_start,
                    "page_end": candidate.page_end,
                    "title": candidate.title,
                }
            )
        answer = " ".join(sentence for _, _, sentence in selected)
        return answer, citations
