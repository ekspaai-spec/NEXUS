from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    role: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    role: str


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    classification: str
    status: str
    source_type: str
    uploaded_at: datetime
    page_count: int = 0
    chunk_count: int = 0

    @field_serializer("uploaded_at")
    def serialize_uploaded_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int


class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class Citation(BaseModel):
    doc_id: str
    chunk_id: str
    page_start: int
    page_end: int
    title: str


class RetrievedChunk(BaseModel):
    chunk_id: str
    doc_id: str
    score: float
    page_start: int
    page_end: int


class QueryResponse(BaseModel):
    query_id: str
    answer: str
    citations: list[Citation]
    retrieved: list[RetrievedChunk]


class ChunkResponse(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    seq: int
    page_start: int
    page_end: int
    text: str
