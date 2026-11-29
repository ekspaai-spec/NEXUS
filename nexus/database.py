from collections.abc import Generator

from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session, sessionmaker

from .models import Base
from .models import Chunk
from .search.embedding import embed, serialize

engine = create_engine(
    "sqlite:///./nexus.db",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db() -> None:
    Base.metadata.create_all(engine)
    run_migrations()


def run_migrations() -> list[str]:
    applied: list[str] = []
    inspector = inspect(engine)
    if "chunks" not in inspector.get_table_names():
        return applied
    chunk_columns = {column["name"] for column in inspector.get_columns("chunks")}
    if "embedding" not in chunk_columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE chunks ADD COLUMN embedding TEXT NOT NULL DEFAULT '[]'")
            )
        applied.append("002_add_chunk_embedding")
    _backfill_embeddings()
    return applied


def _backfill_embeddings() -> int:
    db = SessionLocal()
    try:
        pending = db.execute(select(Chunk).where(Chunk.embedding == "[]")).scalars().all()
        for chunk in pending:
            chunk.embedding = serialize(embed(chunk.text))
        if pending:
            db.commit()
        return len(pending)
    finally:
        db.close()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
