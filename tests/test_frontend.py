from tests.conftest import auth_header, login, make_user, upload_document
from tests.sample_data import INTERNAL_TEXT, PUBLIC_TEXT, RESTRICTED_TEXT, text_bytes


def _setup(client, db_session):
    make_user(db_session, "admin-test", "admin")
    make_user(db_session, "analyst-test", "analyst")
    admin_token = login(client, "admin-test")
    restricted = upload_document(
        client,
        admin_token,
        "SENTETIK-KISITLI.txt",
        text_bytes(RESTRICTED_TEXT),
        "restricted",
    ).json()["doc_id"]
    upload_document(
        client,
        admin_token,
        "SENTETIK-MIMARLIK.txt",
        text_bytes(PUBLIC_TEXT),
        "public",
    )
    internal = upload_document(
        client,
        admin_token,
        "SENTETIK-ICERIK.txt",
        text_bytes(INTERNAL_TEXT),
        "internal",
    ).json()["doc_id"]
    return admin_token, restricted, internal


RESTRICTED_QUERY = "ZXR-45 kişi verisi saklama süresi"
PUBLIC_QUERY = "mikroservis iletişim deseni kuralları"


def test_index_page_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "login-form" in response.text
    assert "/static/app.js" in response.text


def test_static_assets_served(client):
    script = client.get("/static/app.js")
    assert script.status_code == 200
    assert "auth/login" in script.text
    styles = client.get("/static/styles.css")
    assert styles.status_code == 200


def test_chunk_endpoint_admin_full_access(client, db_session):
    admin_token, restricted, _ = _setup(client, db_session)
    response = client.post(
        "/api/v1/query",
        headers=auth_header(admin_token),
        json={"query": RESTRICTED_QUERY, "top_k": 5},
    )
    assert response.status_code == 200
    body = response.json()
    target = None
    for citation in body["citations"]:
        if citation["title"] == "SENTETIK-KISITLI.txt":
            target = citation["chunk_id"]
    assert target, "kisitli parca admin icin bulunmali"
    detail = client.get(f"/api/v1/chunks/{target}", headers=auth_header(admin_token))
    assert detail.status_code == 200
    assert detail.json()["text"]


def test_chunk_endpoint_blocks_unauthorized_role(client, db_session):
    admin_token, _, _ = _setup(client, db_session)
    make_user(db_session, "analyst-x", "analyst")
    analyst_token = login(client, "analyst-x")
    response = client.post(
        "/api/v1/query",
        headers=auth_header(analyst_token),
        json={"query": PUBLIC_QUERY, "top_k": 5},
    )
    body = response.json()
    assert body["citations"]
    chunk_id = body["citations"][0]["chunk_id"]
    assert client.get(f"/api/v1/chunks/{chunk_id}", headers=auth_header(analyst_token)).status_code == 200
    restricted_chunk = client.post(
        "/api/v1/query",
        headers=auth_header(admin_token),
        json={"query": RESTRICTED_QUERY, "top_k": 5},
    ).json()
    restricted_id = restricted_chunk["citations"][0]["chunk_id"]
    denied = client.get(
        f"/api/v1/chunks/{restricted_id}", headers=auth_header(analyst_token)
    )
    assert denied.status_code == 403
    assert "kısıtlı sınıftadır" not in denied.text


def test_chunk_endpoint_unknown_id(client, db_session):
    make_user(db_session, "admin-y", "admin")
    token = login(client, "admin-y")
    response = client.get("/api/v1/chunks/yok-boyle-id", headers=auth_header(token))
    assert response.status_code == 404
