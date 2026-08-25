import pytest
from fastapi.testclient import TestClient

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from main import app
from database import create_db_and_tables, engine
from sqlmodel import Session, SQLModel
from auth.utils import hash_password
from models.user import User

# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def setup_db():
    """Use in-memory SQLite for each test."""
    from sqlalchemy import event
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    yield
    SQLModel.metadata.drop_all(engine)


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def admin_user():
    with Session(engine) as s:
        u = User(username="admin_test", hashed_password=hash_password("Admin@1234!"), role="admin")
        s.add(u)
        s.commit()
        s.refresh(u)
        return u


@pytest.fixture()
def operator_user():
    with Session(engine) as s:
        u = User(username="op_test", hashed_password=hash_password("Op@1234!"), role="operator")
        s.add(u)
        s.commit()
        s.refresh(u)
        return u


@pytest.fixture()
def auditor_user():
    with Session(engine) as s:
        u = User(username="aud_test", hashed_password=hash_password("Aud@1234!"), role="auditor")
        s.add(u)
        s.commit()
        s.refresh(u)
        return u


def _login(client, username, password):
    resp = client.post("/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_login_success(client, admin_user):
    resp = client.post("/auth/login", json={"username": "admin_test", "password": "Admin@1234!"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["role"] == "admin"


def test_login_wrong_password(client, admin_user):
    resp = client.post("/auth/login", json={"username": "admin_test", "password": "wrong"})
    assert resp.status_code == 401


def test_login_unknown_user(client):
    resp = client.post("/auth/login", json={"username": "ghost", "password": "x"})
    assert resp.status_code == 401


def test_me_returns_user(client, operator_user):
    token = _login(client, "op_test", "Op@1234!")
    resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["username"] == "op_test"


def test_me_invalid_token(client):
    resp = client.get("/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
    assert resp.status_code == 401


def test_role_enforcement_auditor_cannot_create_user(client, admin_user, auditor_user):
    token = _login(client, "aud_test", "Aud@1234!")
    resp = client.post(
        "/users/",
        json={"username": "newuser", "password": "Pw@12345!", "role": "operator"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


def test_admin_can_create_user(client, admin_user):
    token = _login(client, "admin_test", "Admin@1234!")
    resp = client.post(
        "/users/",
        json={"username": "newop", "password": "NewOp@1!", "role": "operator"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["username"] == "newop"


def test_duplicate_username_rejected(client, admin_user):
    token = _login(client, "admin_test", "Admin@1234!")
    payload = {"username": "admin_test", "password": "Admin@1234!", "role": "operator"}
    resp = client.post("/users/", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 400
