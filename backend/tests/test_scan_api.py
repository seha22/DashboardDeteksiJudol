import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from main import app
from database import engine
from auth.utils import hash_password
from models.user import User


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
def operator_token(client):
    with Session(engine) as s:
        u = User(username="op", hashed_password=hash_password("Op@1234!"), role="operator")
        s.add(u); s.commit()
    resp = client.post("/auth/login", json={"username": "op", "password": "Op@1234!"})
    return resp.json()["access_token"]


@pytest.fixture()
def auditor_token(client):
    with Session(engine) as s:
        u = User(username="aud", hashed_password=hash_password("Aud@1234!"), role="auditor")
        s.add(u); s.commit()
    resp = client.post("/auth/login", json={"username": "aud", "password": "Aud@1234!"})
    return resp.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


# ── Scan endpoint tests ───────────────────────────────────────────────────────

def test_scan_judol_text(client, operator_token):
    resp = client.post(
        "/scan/",
        json={"input_type": "text", "raw_input": "Daftar slot gacor jackpot maxwin sekarang!"},
        headers=_auth(operator_token),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["classification"] == "judol"
    assert data["risk_score"] > 0
    assert isinstance(data["signals"], list)


def test_scan_clean_text(client, operator_token):
    resp = client.post(
        "/scan/",
        json={"input_type": "text", "raw_input": "Hari ini langit biru cerah di Jakarta."},
        headers=_auth(operator_token),
    )
    assert resp.status_code == 201
    assert resp.json()["classification"] == "clean"


def test_scan_url_string_mode(client, operator_token):
    resp = client.post(
        "/scan/",
        json={"input_type": "url", "raw_input": "https://slot-gacor99.xyz/daftar", "fetch_confirmed": False},
        headers=_auth(operator_token),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["scan_mode"] == "string_only"
    assert data["classification"] == "judol"


def test_scan_empty_input_rejected(client, operator_token):
    resp = client.post(
        "/scan/",
        json={"input_type": "text", "raw_input": "   "},
        headers=_auth(operator_token),
    )
    assert resp.status_code == 422


def test_scan_too_long_rejected(client, operator_token):
    long_text = "a" * 6000
    resp = client.post(
        "/scan/",
        json={"input_type": "text", "raw_input": long_text},
        headers=_auth(operator_token),
    )
    assert resp.status_code == 422


def test_auditor_cannot_scan(client, auditor_token):
    resp = client.post(
        "/scan/",
        json={"input_type": "text", "raw_input": "test input"},
        headers=_auth(auditor_token),
    )
    assert resp.status_code == 403


def test_get_scan_by_id(client, operator_token):
    # Create a scan first
    create_resp = client.post(
        "/scan/",
        json={"input_type": "text", "raw_input": "togel online bandar togel"},
        headers=_auth(operator_token),
    )
    scan_id = create_resp.json()["id"]
    get_resp = client.get(f"/scan/{scan_id}", headers=_auth(operator_token))
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == scan_id


def test_scan_invalid_input_type(client, operator_token):
    resp = client.post(
        "/scan/",
        json={"input_type": "pdf", "raw_input": "some content"},
        headers=_auth(operator_token),
    )
    assert resp.status_code == 422
