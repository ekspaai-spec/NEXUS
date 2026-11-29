import io

import docx
from sqlalchemy import func, select

from nexus.models import Document

from tests.conftest import (
    DEFAULT_PASSWORD,
    auth_header,
    login,
    make_user,
    upload_document,
)
from tests.sample_data import INTERNAL_TEXT, PUBLIC_TEXT, RESTRICTED_TEXT, text_bytes


def setup_users(db_session):
    make_user(db_session, "admin-test", "admin")
    make_user(db_session, "analyst-test", "analyst")
    make_user(db_session, "viewer-test", "viewer")


def setup_documents(client, admin_token: str) -> dict:
    ids = {}
    for filename, text, classification in (
        ("SENTETIK-PUBLIK.txt", PUBLIC_TEXT, "public"),
        ("SENTETIK-ICERIK.txt", INTERNAL_TEXT, "internal"),
        ("SENTETIK-KISITLI.txt", RESTRICTED_TEXT, "restricted"),
    ):
        response = upload_document(client, admin_token, filename, text_bytes(text), classification)
        assert response.status_code == 202, response.text
        ids[classification] = response.json()["doc_id"]
    return ids


def test_scenario1_unauthorized_role_cannot_read_restricted(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    doc_ids = setup_documents(client, admin_token)
    for username in ("analyst-test", "viewer-test"):
        token = login(client, username)
        response = client.get(
            f"/api/v1/documents/{doc_ids['restricted']}", headers=auth_header(token)
        )
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "forbidden"
        assert "SENTETIK-KISITLI" not in response.text
        assert "restricted" not in response.text
        assert "kısıtlı sınıftadır" not in response.text


def test_scenario2_restricted_absent_from_list(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    setup_documents(client, admin_token)

    analyst_response = client.get(
        "/api/v1/documents", headers=auth_header(login(client, "analyst-test"))
    )
    assert analyst_response.status_code == 200
    analyst_titles = {item["title"] for item in analyst_response.json()["items"]}
    assert analyst_titles == {"SENTETIK-PUBLIK.txt", "SENTETIK-ICERIK.txt"}
    assert analyst_response.json()["total"] == 2

    viewer_response = client.get(
        "/api/v1/documents", headers=auth_header(login(client, "viewer-test"))
    )
    assert viewer_response.status_code == 200
    viewer_titles = {item["title"] for item in viewer_response.json()["items"]}
    assert viewer_titles == {"SENTETIK-PUBLIK.txt"}
    assert viewer_response.json()["total"] == 1


def test_scenario3_unauthorized_role_cannot_write(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    doc_ids = setup_documents(client, admin_token)
    for username in ("analyst-test", "viewer-test"):
        token = login(client, username)
        upload_response = upload_document(
            client,
            token,
            "yeni-belge.txt",
            text_bytes(PUBLIC_TEXT),
            "public",
        )
        assert upload_response.status_code == 403
        delete_response = client.delete(
            f"/api/v1/documents/{doc_ids['public']}", headers=auth_header(token)
        )
        assert delete_response.status_code == 403
    count = db_session.execute(
        select(func.count()).select_from(Document).where(Document.deleted.is_(False))
    ).scalar_one()
    assert count == 3


def test_scenario4_missing_or_invalid_token_rejected(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    doc_ids = setup_documents(client, admin_token)
    response = client.get(f"/api/v1/documents/{doc_ids['restricted']}")
    assert response.status_code == 401
    response = client.get(
        f"/api/v1/documents/{doc_ids['restricted']}",
        headers=auth_header("gecersiz-token"),
    )
    assert response.status_code == 401
    assert "SENTETIK" not in response.text


def test_scenario7_authorized_roles_still_access(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    doc_ids = setup_documents(client, admin_token)
    response = client.get(
        f"/api/v1/documents/{doc_ids['restricted']}", headers=auth_header(admin_token)
    )
    assert response.status_code == 200
    analyst_token = login(client, "analyst-test")
    response = client.get(
        f"/api/v1/documents/{doc_ids['internal']}", headers=auth_header(analyst_token)
    )
    assert response.status_code == 200
    viewer_token = login(client, "viewer-test")
    response = client.get(
        f"/api/v1/documents/{doc_ids['public']}", headers=auth_header(viewer_token)
    )
    assert response.status_code == 200


def test_upload_invalid_classification(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    response = upload_document(client, admin_token, "belge.txt", text_bytes(PUBLIC_TEXT), "gizli")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_classification"


def test_upload_duplicate_rejected(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    first = upload_document(client, admin_token, "belge.txt", text_bytes(PUBLIC_TEXT), "public")
    assert first.status_code == 202
    second = upload_document(client, admin_token, "belge.txt", text_bytes(PUBLIC_TEXT), "public")
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "duplicate_document"


def test_upload_unsupported_type(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    response = upload_document(client, admin_token, "belge.exe", b"MZ...", "public")
    assert response.status_code == 400


def test_upload_docx_extracted(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    buffer = io.BytesIO()
    document = docx.Document()
    document.add_paragraph(INTERNAL_TEXT)
    document.save(buffer)
    response = upload_document(
        client, admin_token, "SENTETIK-ICERIK.docx", buffer.getvalue(), "internal"
    )
    assert response.status_code == 202
    detail = client.get(
        f"/api/v1/documents/{response.json()['doc_id']}", headers=auth_header(admin_token)
    ).json()
    assert detail["status"] == "indexed"
    assert detail["chunk_count"] > 0


def test_upload_page_metadata_for_txt(client, db_session):
    setup_users(db_session)
    admin_token = login(client, "admin-test")
    response = upload_document(client, admin_token, "belge.txt", text_bytes(PUBLIC_TEXT), "public")
    detail = client.get(
        f"/api/v1/documents/{response.json()['doc_id']}", headers=auth_header(admin_token)
    ).json()
    assert detail["page_count"] == 1
    assert detail["chunk_count"] >= 1
