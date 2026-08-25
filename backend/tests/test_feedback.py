import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel
import json

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from main import app
from database import engine
from auth.utils import hash_password
from models.user import User
from models.scan import ScanResult


@pytest.fixture(autouse=True)
def setup_db():
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    yield
    SQLModel.metadata.drop_all(engine)


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def admin_token(client):
    with Session(engine) as s:
        u = User(username="adm", hashed_password=hash_password("Adm@1234!"), role="admin")
        s.add(u); s.commit()
    return client.post("/auth/login", json={"username": "adm", "password": "Adm@1234!"}).json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _seed_scan():
    with Session(engine) as s:
        r = ScanResult(
            input_type="text",
            raw_input="contoh teks judol",
            classification="judol",
            risk_score=80,
            signals=json.dumps([]),
            scan_mode="string_only",
            scanned_by=1,
        )
        s.add(r)
        s.commit()
        s.refresh(r)
        return r.id


def test_feedback_benar(client, admin_token):
    report_id = _seed_scan()
    resp = client.patch(
        f"/reports/{report_id}/feedback",
        json={"feedback": "benar"},
        headers=_auth(admin_token),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["feedback"] == "benar"
    assert data["feedback_classification"] is None


def test_feedback_salah_with_classification(client, admin_token):
    report_id = _seed_scan()
    resp = client.patch(
        f"/reports/{report_id}/feedback",
        json={"feedback": "salah", "feedback_classification": "hoaks"},
        headers=_auth(admin_token),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["feedback"] == "salah"
    assert data["feedback_classification"] == "hoaks"


def test_feedback_salah_without_classification(client, admin_token):
    report_id = _seed_scan()
    resp = client.patch(
        f"/reports/{report_id}/feedback",
        json={"feedback": "salah"},
        headers=_auth(admin_token),
    )
    assert resp.status_code == 422


def test_feedback_nonexistent_report(client, admin_token):
    resp = client.patch(
        "/reports/99999/feedback",
        json={"feedback": "benar"},
        headers=_auth(admin_token),
    )
    assert resp.status_code == 404


def test_list_reports_feedback_filter_belum(client, admin_token):
    # Seed two scans; submit feedback on only the first
    id1 = _seed_scan()
    _seed_scan()
    client.patch(
        f"/reports/{id1}/feedback",
        json={"feedback": "benar"},
        headers=_auth(admin_token),
    )
    resp = client.get("/reports/?feedback=belum", headers=_auth(admin_token))
    assert resp.status_code == 200
    data = resp.json()
    # Only the second scan (no feedback) should appear
    assert len(data) == 1
    assert data[0]["feedback"] is None
