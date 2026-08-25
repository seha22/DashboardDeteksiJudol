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


@pytest.fixture()
def auditor_token(client):
    with Session(engine) as s:
        u = User(username="aud", hashed_password=hash_password("Aud@1234!"), role="auditor")
        s.add(u); s.commit()
    return client.post("/auth/login", json={"username": "aud", "password": "Aud@1234!"}).json()["access_token"]


def _seed_scans(n=5):
    classifications = ["judol", "hoaks", "clean", "mixed", "judol"]
    with Session(engine) as s:
        for i in range(n):
            r = ScanResult(
                input_type="text",
                raw_input=f"synthetic input {i}",
                classification=classifications[i % len(classifications)],
                risk_score=20 * i,
                signals=json.dumps([]),
                scan_mode="string_only",
                scanned_by=1,
            )
            s.add(r)
        s.commit()


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_list_reports_empty(client, admin_token):
    resp = client.get("/reports/", headers=_auth(admin_token))
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_reports_with_data(client, admin_token):
    _seed_scans()
    resp = client.get("/reports/", headers=_auth(admin_token))
    assert resp.status_code == 200
    assert len(resp.json()) == 5


def test_filter_by_classification(client, admin_token):
    _seed_scans()
    resp = client.get("/reports/?classification=judol", headers=_auth(admin_token))
    data = resp.json()
    assert all(r["classification"] == "judol" for r in data)


def test_filter_by_min_score(client, admin_token):
    _seed_scans()
    resp = client.get("/reports/?min_score=60", headers=_auth(admin_token))
    data = resp.json()
    assert all(r["risk_score"] >= 60 for r in data)


def test_export_csv(client, admin_token):
    _seed_scans()
    resp = client.get("/reports/export?format=csv", headers=_auth(admin_token))
    assert resp.status_code == 200
    assert "text/csv" in resp.headers["content-type"]
    assert b"classification" in resp.content


def test_export_json(client, admin_token):
    _seed_scans()
    resp = client.get("/reports/export?format=json", headers=_auth(admin_token))
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) == 5


def test_auditor_cannot_export(client, auditor_token):
    resp = client.get("/reports/export?format=csv", headers=_auth(auditor_token))
    assert resp.status_code == 403


def test_pagination(client, admin_token):
    _seed_scans(10)
    resp = client.get("/reports/?page=1&page_size=3", headers=_auth(admin_token))
    assert len(resp.json()) == 3
    resp2 = client.get("/reports/?page=2&page_size=3", headers=_auth(admin_token))
    assert len(resp2.json()) == 3
