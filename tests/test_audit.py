import json

from nexus.models import AuditLog

from tests.conftest import login, make_user, upload_document
from tests.sample_data import RESTRICTED_TEXT, text_bytes


def test_scenario6_access_denied_is_logged_without_content(client, db_session):
    make_user(db_session, "admin-test", "admin")
    make_user(db_session, "analyst-test", "analyst")
    admin_token = login(client, "admin-test")
    response = upload_document(
        client, admin_token, "SENTETIK-KISITLI.txt", text_bytes(RESTRICTED_TEXT), "restricted"
    )
    doc_id = response.json()["doc_id"]
    analyst_token = login(client, "analyst-test")
    denied = client.get(f"/api/v1/documents/{doc_id}", headers={"Authorization": f"Bearer {analyst_token}"})
    assert denied.status_code == 403

    records = db_session.query(AuditLog).filter(AuditLog.action == "access_denied").all()
    assert len(records) == 1
    record = records[0]
    assert record.outcome == "denied"
    assert record.resource == doc_id
    dumped = json.dumps(record.detail, ensure_ascii=False)
    assert "SENTETIK-KISITLI" not in dumped
    assert record.detail["classification"] == "restricted"

