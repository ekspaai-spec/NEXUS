from tests.conftest import auth_header, login, make_user, upload_document
from tests.sample_data import PUBLIC_TEXT, RESTRICTED_TEXT, text_bytes


RESTRICTED_QUERY = "ZXR-45 kişi verisi saklama süresi"
PUBLIC_QUERY = "mikroservis iletişim deseni kuralları"


def _setup(client, db_session):
    make_user(db_session, "admin-flow", "admin")
    make_user(db_session, "analyst-flow", "analyst")
    make_user(db_session, "viewer-flow", "viewer")
    admin_token = login(client, "admin-flow")
    upload_document(
        client, admin_token, "SENTETIK-KISITLI.txt", text_bytes(RESTRICTED_TEXT), "restricted"
    )
    upload_document(
        client, admin_token, "SENTETIK-MIMARLIK.txt", text_bytes(PUBLIC_TEXT), "public"
    )
    return admin_token


def test_admin_flow_login_query_open_citation(client, db_session):
    admin_token = _setup(client, db_session)
    query = client.post(
        "/api/v1/query",
        headers=auth_header(admin_token),
        json={"query": PUBLIC_QUERY, "top_k": 5},
    )
    assert query.status_code == 200
    body = query.json()
    assert body["answer"]
    assert body["citations"]
    citation = body["citations"][0]
    assert citation["title"] == "SENTETIK-MIMARLIK.txt"
    chunk = client.get(
        f"/api/v1/chunks/{citation['chunk_id']}", headers=auth_header(admin_token)
    )
    assert chunk.status_code == 200
    chunk_body = chunk.json()
    assert chunk_body["title"] == citation["title"]
    assert chunk_body["text"]
    assert chunk_body["page_start"] >= 1


def test_analyst_flow_cannot_access_restricted_content(client, db_session):
    _setup(client, db_session)
    analyst_token = login(client, "analyst-flow")

    restricted_query = client.post(
        "/api/v1/query",
        headers=auth_header(analyst_token),
        json={"query": RESTRICTED_QUERY, "top_k": 5},
    )
    assert restricted_query.status_code == 200
    body = restricted_query.json()
    assert body["retrieved"] == []
    assert body["citations"] == []
    assert "ZXR-45" not in restricted_query.text
    assert "SENTETIK-KISITLI" not in restricted_query.text

    public_query = client.post(
        "/api/v1/query",
        headers=auth_header(analyst_token),
        json={"query": PUBLIC_QUERY, "top_k": 5},
    )
    assert public_query.status_code == 200
    public_body = public_query.json()
    assert public_body["citations"]
    citation = public_body["citations"][0]
    opened = client.get(
        f"/api/v1/chunks/{citation['chunk_id']}", headers=auth_header(analyst_token)
    )
    assert opened.status_code == 200


def test_viewer_flow_cannot_see_restricted_or_internal(client, db_session):
    _setup(client, db_session)
    viewer_token = login(client, "viewer-flow")
    for query_text in (RESTRICTED_QUERY, "nakit akış projeksiyonu"):
        response = client.post(
            "/api/v1/query",
            headers=auth_header(viewer_token),
            json={"query": query_text, "top_k": 5},
        )
        assert response.status_code == 200
        body = response.json()
        for citation in body["citations"]:
            assert citation["title"] == "SENTETIK-MIMARLIK.txt"
        assert "ZXR-45" not in response.text
        assert "SENTETIK-KISITLI" not in response.text
