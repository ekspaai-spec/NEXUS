from tests.conftest import auth_header, login, make_user, upload_document
from tests.sample_data import INTERNAL_TEXT, PUBLIC_TEXT, RESTRICTED_TEXT, text_bytes
from nexus.models import Chunk as ChunkTable


def _setup_corpus(client, db_session):
    make_user(db_session, "admin-test", "admin")
    make_user(db_session, "analyst-test", "analyst")
    make_user(db_session, "viewer-test", "viewer")
    admin_token = login(client, "admin-test")
    ids = {}
    for filename, text, classification in (
        ("SENTETIK-MIMARLIK.txt", PUBLIC_TEXT, "public"),
        ("SENTETIK-FINANS.txt", INTERNAL_TEXT, "internal"),
        ("SENTETIK-KISITLI.txt", RESTRICTED_TEXT, "restricted"),
    ):
        response = upload_document(client, admin_token, filename, text_bytes(text), classification)
        assert response.status_code == 202, response.text
        ids[classification] = response.json()["doc_id"]
    return admin_token, ids


def test_query_requires_authentication(client, db_session):
    response = client.post("/api/v1/query", json={"query": "mikroservis"})
    assert response.status_code == 401


def test_query_access_filter_excludes_restricted_before_ranking(client, db_session):
    _setup_corpus(client, db_session)
    analyst_token = login(client, "analyst-test")
    response = client.post(
        "/api/v1/query",
        headers=auth_header(analyst_token),
        json={"query": "kişi verisi saklama süresi kuralları"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "SENTETIK-KISITLI" not in response.text
    for item in body["retrieved"] + body["citations"]:
        assert "SENTETIK-KISITLI" not in str(item)


def test_query_viewer_sees_only_public(client, db_session):
    _setup_corpus(client, db_session)
    viewer_token = login(client, "viewer-test")
    response = client.post(
        "/api/v1/query",
        headers=auth_header(viewer_token),
        json={"query": "mikroservis iletişim deseni kuralları"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["citations"], "public belge için atıf beklenir"
    for citation in body["citations"]:
        assert citation["title"] == "SENTETIK-MIMARLIK.txt"


def test_query_citations_are_verifiable(client, db_session):
    _setup_corpus(client, db_session)
    admin_token = login(client, "admin-test")
    response = client.post(
        "/api/v1/query",
        headers=auth_header(admin_token),
        json={"query": "mikroservis iletişim deseni kuralları"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["answer"], "yanıt boş olmamalı"
    assert body["citations"], "her yanıt için en az bir atıf bulunmalı"
    chunk_ids = {chunk.id for chunk in db_session.query(ChunkTable).all()}
    for citation in body["citations"]:
        assert citation["chunk_id"] in chunk_ids
        assert citation["page_start"] >= 1
        assert citation["page_start"] <= citation["page_end"]
        assert citation["title"]


def test_query_blank_rejected(client, db_session):
    _setup_corpus(client, db_session)
    admin_token = login(client, "admin-test")
    response = client.post(
        "/api/v1/query",
        headers=auth_header(admin_token),
        json={"query": "   "},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_query"
