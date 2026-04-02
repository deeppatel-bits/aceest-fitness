"""
test_app.py — ACEest Fitness API Test Suite
Run with: pytest tests/ -v
"""
import os
import sys
import json
import sqlite3
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import app as flask_app


# ── Fixtures ──────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def use_temp_db(tmp_path, monkeypatch):
    """
    Give every test its own real on-disk SQLite file.
    monkeypatch swaps DB_NAME in the app module so get_db()
    always opens the test database — not the production one.
    """
    db = str(tmp_path / "test.db")
    monkeypatch.setattr(flask_app, "DB_NAME", db)
    flask_app.init_db()
    yield


@pytest.fixture
def client():
    flask_app.app.config["TESTING"] = True
    with flask_app.app.test_client() as c:
        yield c


# ── Helper ────────────────────────────────────────────────────

def add_client(client, name="Alice", **kwargs):
    return client.post(
        "/clients",
        data=json.dumps({"name": name, **kwargs}),
        content_type="application/json",
    )


# ── Health ────────────────────────────────────────────────────

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert json.loads(r.data)["status"] == "healthy"


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    assert json.loads(r.data)["status"] == "ok"


# ── Clients ───────────────────────────────────────────────────

def test_add_client(client):
    r = add_client(client, "Bob")
    assert r.status_code == 201
    assert "Bob" in json.loads(r.data)["message"]


def test_add_client_missing_name(client):
    r = client.post("/clients",
                    data=json.dumps({"age": 25}),
                    content_type="application/json")
    assert r.status_code == 400


def test_add_duplicate_client(client):
    add_client(client, "Carol")
    r = add_client(client, "Carol")
    assert r.status_code == 409


def test_get_clients_empty(client):
    r = client.get("/clients")
    assert r.status_code == 200
    assert json.loads(r.data) == []


def test_get_clients_returns_added(client):
    add_client(client, "Dave")
    names = [c["name"] for c in json.loads(client.get("/clients").data)]
    assert "Dave" in names


def test_get_single_client(client):
    add_client(client, "Eve", age=28)
    r = client.get("/clients/Eve")
    assert r.status_code == 200
    assert json.loads(r.data)["age"] == 28


def test_get_missing_client(client):
    assert client.get("/clients/Ghost").status_code == 404


def test_delete_client(client):
    add_client(client, "Frank")
    assert client.delete("/clients/Frank").status_code == 200
    assert client.get("/clients/Frank").status_code == 404


def test_delete_missing_client(client):
    assert client.delete("/clients/Nobody").status_code == 404


def test_update_client(client):
    add_client(client, "Grace", age=20)
    client.put("/clients/Grace",
               data=json.dumps({"age": 30}),
               content_type="application/json")
    assert json.loads(client.get("/clients/Grace").data)["age"] == 30


# ── Program Generator ─────────────────────────────────────────

def test_generate_program(client):
    add_client(client, "Hank")
    r = client.post("/clients/Hank/generate-program")
    assert r.status_code == 200
    body = json.loads(r.data)
    assert body["program"] != ""
    assert body["type"] in flask_app.PROGRAM_TEMPLATES


def test_generate_program_unknown_client(client):
    assert client.post("/clients/Nobody/generate-program").status_code == 404


# ── Membership ────────────────────────────────────────────────

def test_check_membership(client):
    add_client(client, "Ivy", membership_status="Active", membership_end="2025-12-31")
    body = json.loads(client.get("/clients/Ivy/membership").data)
    assert body["status"] == "Active"
    assert body["renewal_date"] == "2025-12-31"


def test_check_membership_missing_client(client):
    assert client.get("/clients/Nobody/membership").status_code == 404


# ── Workouts ──────────────────────────────────────────────────

def test_add_and_get_workout(client):
    add_client(client, "Jake")
    r = client.post("/clients/Jake/workouts",
                    data=json.dumps({"workout_type": "Cardio", "duration_min": 30}),
                    content_type="application/json")
    assert r.status_code == 201
    workouts = json.loads(client.get("/clients/Jake/workouts").data)
    assert workouts[0]["workout_type"] == "Cardio"


def test_add_workout_missing_client(client):
    r = client.post("/clients/Nobody/workouts",
                    data=json.dumps({"workout_type": "Cardio"}),
                    content_type="application/json")
    assert r.status_code == 404


# ── Progress ──────────────────────────────────────────────────

def test_add_and_get_progress(client):
    add_client(client, "Kim")
    client.post("/clients/Kim/progress",
                data=json.dumps({"week": "2024-W01", "adherence": 90}),
                content_type="application/json")
    rows = json.loads(client.get("/clients/Kim/progress").data)
    assert rows[0]["adherence"] == 90


def test_add_progress_missing_fields(client):
    add_client(client, "Leo")
    r = client.post("/clients/Leo/progress",
                    data=json.dumps({"week": "2024-W01"}),
                    content_type="application/json")
    assert r.status_code == 400