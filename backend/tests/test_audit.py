import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from main import app
from database import engine
from auth.utils import hash_password
from models.user import User
from models.audit import AuditLog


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


@pytest.fixture()
def operator_token(client):
    with Session(engine) as s:
        u = User(username="op", hashed_password=hash_password("Op@1234!"), role="operator")
        s.add(u); s.commit()
    return client.post("/auth/login", json={"username": "op", "password": "Op@1234!"}).json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_creates_audit_entry(client, admin_token):
    """Login action should have been recorded."""
    resp = client.get("/audit/", headers=_auth(admin_token))
    assert resp.status_code == 200
    actions = [entry["action"] for entry in resp.json()]
    assert "login" in actions


def test_scan_creates_audit_entry(client, operator_token, admin_token):
    client.post(
        "/scan/",
        json={"input_type": "text", "raw_input": "slot gacor jackpot maxwin"},
        headers=_auth(operator_token),
    )
    resp = client.get("/audit/", headers=_auth(admin_token))
    actions = [entry["action"] for entry in resp.json()]
    assert "scan" in actions


def test_operator_cannot_read_audit(client, operator_token):
    resp = client.get("/audit/", headers=_auth(operator_token))
    assert resp.status_code == 403


def test_audit_log_is_append_only():
    """There is no DELETE /audit endpoint — verified by inspecting registered routes."""
    from main import app as _app
    from fastapi.routing import APIRoute
    delete_audit_routes = [
        r for r in _app.routes
        if isinstance(r, APIRoute)
        and "audit" in r.path
        and "DELETE" in r.methods
    ]
    assert len(delete_audit_routes) == 0


def test_audit_filter_by_action(client, admin_token, operator_token):
    # Trigger a scan to create a 'scan' audit entry
    client.post(
        "/scan/",
        json={"input_type": "text", "raw_input": "bocoran slot gacor"},
        headers=_auth(operator_token),
    )
    resp = client.get("/audit/?action=scan", headers=_auth(admin_token))
    assert resp.status_code == 200
    data = resp.json()
    assert all(e["action"] == "scan" for e in data)
