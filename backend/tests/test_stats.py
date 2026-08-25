import json
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel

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
def operator_token(client):
    with Session(engine) as s:
        u = User(username="op", hashed_password=hash_password("Op@1234!"), role="operator")
        s.add(u)
        s.commit()
    resp = client.post("/auth/login", json={"username": "op", "password": "Op@1234!"})
    return resp.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _seed_scan(classification: str = "judol", risk_score: int = 80):
    with Session(engine) as s:
        r = ScanResult(
            input_type="text",
            raw_input="test input",
            classification=classification,
            risk_score=risk_score,
            signals=json.dumps([]),
            scan_mode="string_only",
            scanned_by=None,
        )
        s.add(r)
        s.commit()


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_stats_unauthenticated(client):
    resp = client.get("/stats/")
    # HTTPBearer returns 403 when Authorization header is absent entirely
    assert resp.status_code in (401, 403)


def test_stats_empty_db(client, operator_token):
    resp = client.get("/stats/", headers=_auth(operator_token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert data["avg_score"] == 0.0
    assert set(data["by_classification"].keys()) == {"judol", "hoaks", "mixed", "clean"}
    assert len(data["trend"]) == 7


def test_stats_shape(client, operator_token):
    _seed_scan("judol", 60)
    _seed_scan("hoaks", 40)
    _seed_scan("clean", 10)
    resp = client.get("/stats/", headers=_auth(operator_token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 0
    bc = data["by_classification"]
    assert set(bc.keys()) == {"judol", "hoaks", "mixed", "clean"}
    assert len(data["trend"]) <= 7
    # Trend points each have the required keys
    for point in data["trend"]:
        assert set(point.keys()) == {"date", "total", "judol", "hoaks", "mixed", "clean"}


def test_stats_total_increases(client, operator_token):
    resp_before = client.get("/stats/", headers=_auth(operator_token))
    total_before = resp_before.json()["total"]

    _seed_scan("mixed", 50)

    resp_after = client.get("/stats/", headers=_auth(operator_token))
    total_after = resp_after.json()["total"]

    assert total_after == total_before + 1


def test_stats_by_classification_counts(client, operator_token):
    _seed_scan("judol", 80)
    _seed_scan("judol", 90)
    _seed_scan("hoaks", 50)
    _seed_scan("clean", 5)

    resp = client.get("/stats/", headers=_auth(operator_token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 4
    bc = data["by_classification"]
    assert bc["judol"] == 2
    assert bc["hoaks"] == 1
    assert bc["mixed"] == 0
    assert bc["clean"] == 1


def test_stats_avg_score(client, operator_token):
    _seed_scan("judol", 60)
    _seed_scan("hoaks", 40)

    resp = client.get("/stats/", headers=_auth(operator_token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["avg_score"] == 50.0


def test_stats_trend_today_counts(client, operator_token):
    _seed_scan("judol", 80)
    _seed_scan("hoaks", 50)

    resp = client.get("/stats/", headers=_auth(operator_token))
    data = resp.json()
    # Last entry in trend is today
    last = data["trend"][-1]
    assert last["total"] == 2
    assert last["judol"] == 1
    assert last["hoaks"] == 1
