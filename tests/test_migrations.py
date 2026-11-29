import sqlite3

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import nexus.database as database_module
import nexus.config as app_config
from nexus.main import create_app
from nexus.models import Chunk
from nexus.security import hash_password

from tests.conftest import auth_header


LEGACY_TEXT = (
    "Bu belge eski surumden gelen sentetik bir finans raporudur. "
    "Nakit akis projeksiyonu cetrek bazinda izlenir. "
    "Butce sapmalari yuzde besi asan kalemlerde aciklanir."
)


def _build_legacy_db(path) -> None:
    connection = sqlite3.connect(path)
    cursor = connection.cursor()
    cursor.executescript(
        """
        CREATE TABLE users (
            id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, role TEXT NOT NULL,
            created_at TIMESTAMP NOT NULL, is_active INTEGER NOT NULL,
            failed_attempts INTEGER NOT NULL, locked_until TIMESTAMP
        );
        CREATE TABLE documents (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, classification TEXT NOT NULL,
            source_type TEXT NOT NULL, original_filename TEXT NOT NULL,
            content_hash TEXT NOT NULL, uploaded_by TEXT NOT NULL,
            uploaded_at TIMESTAMP NOT NULL, status TEXT NOT NULL,
            language TEXT NOT NULL, metadata TEXT, deleted INTEGER NOT NULL,
            deleted_at TIMESTAMP
        );
        CREATE TABLE chunks (
            id TEXT PRIMARY KEY, doc_id TEXT NOT NULL, seq INTEGER NOT NULL,
            text TEXT NOT NULL, page_start INTEGER NOT NULL,
            page_end INTEGER NOT NULL, token_count INTEGER NOT NULL
        );
        CREATE TABLE audit_logs (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL, action TEXT NOT NULL,
            resource TEXT, outcome TEXT NOT NULL, timestamp TIMESTAMP NOT NULL,
            detail TEXT
        );
        """
    )
    cursor.execute(
        "INSERT INTO users VALUES (?, ?, ?, ?, datetime('now'), 1, 0, NULL)",
        ("legacy-admin-id", "legacy-admin", hash_password("parola-test-123"), "admin"),
    )
    cursor.execute(
        "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), ?, ?, NULL, 0, NULL)",
        (
            "legacy-doc-id",
            "ESKI-FINANS-RAPORU.txt",
            "internal",
            "txt",
            "ESKI-FINANS-RAPORU.txt",
            "legacy-hash-001",
            "legacy-admin-id",
            "indexed",
            "tr",
        ),
    )
    cursor.execute(
        "INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("legacy-chunk-1", "legacy-doc-id", 0, LEGACY_TEXT, 1, 1, 25),
    )
    cursor.execute(
        "INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("legacy-chunk-2", "legacy-doc-id", 1, "Ikinci parca icinde butce kalemleri vardir.", 1, 1, 7),
    )
    connection.commit()
    connection.close()


def test_legacy_database_migration_preserves_documents_and_enables_query(
    tmp_path, monkeypatch
):
    legacy_path = tmp_path / "legacy.db"
    _build_legacy_db(legacy_path)

    legacy_engine = create_engine(
        f"sqlite:///{legacy_path}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(database_module, "engine", legacy_engine)
    monkeypatch.setattr(
        database_module,
        "SessionLocal",
        sessionmaker(bind=legacy_engine, autoflush=False, expire_on_commit=False),
    )
    monkeypatch.setattr(app_config, "SEED_DEMO_USERS", False)

    with TestClient(create_app(initialize_db=True)) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"username": "legacy-admin", "password": "parola-test-123"},
        )
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]

        listing = client.get("/api/v1/documents", headers=auth_header(token))
        assert listing.status_code == 200
        titles = {item["title"] for item in listing.json()["items"]}
        assert "ESKI-FINANS-RAPORU.txt" in titles

        query = client.post(
            "/api/v1/query",
            headers=auth_header(token),
            json={"query": "nakit akis projeksiyonu cetrek bazinda", "top_k": 5},
        )
        assert query.status_code == 200, query.text
        body = query.json()
        assert body["citations"], "yukselme sonrasi eski parca sorgulanabilmeli"
        assert body["citations"][0]["title"] == "ESKI-FINANS-RAPORU.txt"

    session = sessionmaker(bind=legacy_engine)()
    legacy_chunks = session.query(Chunk).all()
    assert len(legacy_chunks) == 2
    for chunk in legacy_chunks:
        assert chunk.embedding != "[]"
    assert legacy_chunks[0].text == LEGACY_TEXT
    assert legacy_chunks[0].token_count == 25
