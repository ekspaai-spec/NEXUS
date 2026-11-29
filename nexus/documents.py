import hashlib
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .audit import log_action
from .auth import get_current_user, require_roles
from .chunking import chunk_pages
from .config import CHUNK_MAX_WORDS, MAX_UPLOAD_MB
from .constants import ALLOWED_READ, Classification
from .database import get_db
from .errors import ApiError
from .extraction import extract_pages
from .models import Chunk, Document, User, utcnow
from .schemas import (
    ChunkResponse,
    DocumentListResponse,
    DocumentResponse,
    QueryRequest,
    QueryResponse,
)
from .search.embedding import embed, serialize
from .search.service import SearchService

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}

_ALLOWED_SUFFIXES = {"pdf", "txt", "docx"}
_VALID_CLASSIFICATIONS = {item.value for item in Classification}


def _get_document_or_404(db: Session, doc_id: str) -> Document:
    document = db.get(Document, doc_id)
    if document is None or document.deleted:
        raise ApiError(404, "not_found", "Belge bulunamadı.")
    return document


def _check_read_access(db: Session, document: Document, user: User) -> None:
    if document.classification not in ALLOWED_READ[user.role]:
        log_action(
            db,
            user.id,
            "access_denied",
            "denied",
            resource=document.id,
            detail={"classification": document.classification},
        )
        db.commit()
        raise ApiError(403, "forbidden", "Bu belgeye erişiminiz yok.")


def _to_response(document: Document) -> DocumentResponse:
    page_count = max((chunk.page_end for chunk in document.chunks), default=0)
    return DocumentResponse(
        id=document.id,
        title=document.title,
        classification=document.classification,
        status=document.status,
        source_type=document.source_type,
        uploaded_at=document.uploaded_at,
        page_count=page_count,
        chunk_count=len(document.chunks),
    )


@router.post("/documents", status_code=202, response_model=dict)
def upload_document(
    file: UploadFile = File(...),
    classification: str = Form(...),
    title: str | None = Form(None),
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    if classification not in _VALID_CLASSIFICATIONS:
        raise ApiError(400, "invalid_classification", "Sınıflandırma değeri geçersiz.")
    content = file.file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ApiError(413, "file_too_large", "Dosya çok büyük.")
    original_filename = file.filename or "belge"
    suffix = original_filename.rsplit(".", 1)[-1].lower() if "." in original_filename else ""
    if suffix not in _ALLOWED_SUFFIXES:
        raise ApiError(400, "unsupported_file_type", "Desteklenen türler: PDF, TXT, DOCX.")
    content_hash = hashlib.sha256(content).hexdigest()
    duplicate = db.execute(
        select(Document).where(
            Document.content_hash == content_hash,
            Document.original_filename == original_filename,
            Document.deleted.is_(False),
        )
    ).scalar_one_or_none()
    if duplicate is not None:
        raise ApiError(409, "duplicate_document", "Bu belge zaten yüklenmiş.")
    try:
        pages = extract_pages(original_filename, content)
    except Exception:
        raise ApiError(400, "extraction_failed", "Belge içeriği okunamadı.") from None
    full_text = "".join(text for _, text in pages).strip()
    if not full_text:
        raise ApiError(400, "empty_document", "Belgede okunabilir metin bulunamadı.")
    document = Document(
        title=title or original_filename,
        classification=classification,
        source_type=suffix,
        original_filename=original_filename,
        content_hash=content_hash,
        uploaded_by=user.id,
        status="indexed",
    )
    db.add(document)
    db.flush()
    chunks = chunk_pages(pages, max_words=CHUNK_MAX_WORDS)
    for chunk in chunks:
        db.add(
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
    log_action(
        db,
        user.id,
        "upload",
        "success",
        resource=document.id,
        detail={"classification": classification, "chunks": len(chunks)},
    )
    db.commit()
    return {"doc_id": document.id, "status": document.status, "classification": classification}


@router.get("/documents", response_model=DocumentListResponse)
def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    allowed = ALLOWED_READ[user.role]
    base = select(Document).where(
        Document.deleted.is_(False), Document.classification.in_(allowed)
    )
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    items = db.execute(
        base.order_by(Document.uploaded_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()
    return DocumentListResponse(
        items=[_to_response(document) for document in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/documents/{doc_id}", response_model=DocumentResponse)
def get_document(
    doc_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    document = _get_document_or_404(db, doc_id)
    _check_read_access(db, document, user)
    return _to_response(document)


@router.delete("/documents/{doc_id}", status_code=204)
def delete_document(
    doc_id: str,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> None:
    document = _get_document_or_404(db, doc_id)
    document.deleted = True
    document.deleted_at = utcnow()
    document.status = "deleted"
    log_action(db, user.id, "delete", "success", resource=document.id)
    db.commit()


@router.post("/query")
def query(
    body: QueryRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QueryResponse:
    if not body.query.strip():
        raise ApiError(400, "invalid_query", "Sorgu boş olamaz.")
    service = SearchService(db)
    result = service.search(body.query.strip(), user.role, top_k=body.top_k)
    log_action(db, user.id, "query", "success", resource=result["query_id"])
    db.commit()
    return QueryResponse(
        query_id=result["query_id"],
        answer=result["answer"],
        citations=result["citations"],
        retrieved=result["retrieved"],
    )


@router.get("/chunks/{chunk_id}", response_model=ChunkResponse)
def get_chunk(
    chunk_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChunkResponse:
    chunk = db.get(Chunk, chunk_id)
    if chunk is None:
        raise ApiError(404, "not_found", "Parça bulunamadı.")
    document = db.get(Document, chunk.doc_id)
    if document is None or document.deleted:
        raise ApiError(404, "not_found", "Belge bulunamadı.")
    _check_read_access(db, document, user)
    return ChunkResponse(
        chunk_id=chunk.id,
        doc_id=document.id,
        title=document.title,
        seq=chunk.seq,
        page_start=chunk.page_start,
        page_end=chunk.page_end,
        text=chunk.text,
    )
