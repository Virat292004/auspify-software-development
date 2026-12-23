import os
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


@pytest.fixture
def client(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to a dedicated exams_test database.")
    assert make_url(url).database == "exams_test"
    monkeypatch.setenv("DATABASE_URL", url)
    from main import Base, User, app, engine, password_hash
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            db.add(User(name="Coordinator", email="admin@example.com", role="admin",
                        password_hash=password_hash("TestAdmin123!")))
            db.commit()
        with TestClient(app) as client:
            yield client
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_exam_lifecycle_and_security(client):
    def auth(result):
        assert result.status_code in (200, 201)
        return {"Authorization": "Bearer " + result.json()["token"]}

    admin = auth(client.post("/auth/login", json={"email": "admin@example.com", "password": "TestAdmin123!"}))
    student = auth(client.post("/auth/register", json={"name": "Test Student", "email": "student@example.com", "password": "PassWord123!", "role": "admin"}))
    other = auth(client.post("/auth/register", json={"name": "Other Student", "email": "other@example.com", "password": "PassWord123!"}))
    assert client.get("/auth/me", headers=student).json()["role"] == "student"
    assert client.get("/exams").status_code == 401
    assert client.get("/admin/report", headers=student).status_code == 403
    assert client.post("/auth/login", json={"email": "student@example.com", "password": "WrongPassword"}).status_code == 401
    payload = {"title": "SQL Basics", "subject": "Database", "description": "Practice queries", "minutes": 5,
               "questions": [{"prompt": "Which clause filters rows?", "options": ["WHERE", "FROM", "SELECT", "ORDER BY"],
                              "correct": 0, "explanation": "WHERE filters matching rows."}]}
    exam = client.post("/admin/exams", headers=admin, json=payload)
    assert exam.status_code == 201
    key = exam.json()["id"]
    assert client.get("/exams", headers=student).json() == []
    assert client.post(f"/admin/exams/{key}/publish", headers=admin).status_code == 200
    assert client.put(f"/admin/exams/{key}", headers=admin, json=payload).status_code == 409
    attempt = client.post(f"/exams/{key}/start", headers=student).json()
    url = f"/attempts/{attempt['id']}"
    assert client.post(f"/exams/{key}/start", headers=student).json()["id"] == attempt["id"]
    assert client.get(url, headers=other).status_code == 404
    assert "correct" not in client.get(url, headers=student).json()["questions"][0]
    assert client.put(url + "/answer", headers=student, json={"index": 1, "choice": 0}).status_code == 422
    assert client.put(url + "/answer", headers=student, json={"index": 0, "choice": 0}).status_code == 200
    assert client.get(url, headers=student).json()["answers"] == {"0": 0}
    assert client.post(url + "/submit", headers=student).json()["score"] == 1
    assert client.post(url + "/submit", headers=student).json()["score"] == 1
    assert client.put(url + "/answer", headers=student, json={"index": 0, "choice": 1}).status_code == 409
    assert client.get(url, headers=student).json()["questions"][0]["correct"] == 0
    assert client.get("/results", headers=student).json()[0]["score"] == 1

    from main import Attempt, engine, now
    expired = client.post(f"/exams/{key}/start", headers=other).json()
    with Session(engine) as db:
        row = db.get(Attempt, expired["id"])
        row.deadline = now() - timedelta(seconds=1)
        db.commit()
    expired_url = f"/attempts/{expired['id']}"
    assert client.put(expired_url + "/answer", headers=other, json={"index": 0, "choice": 0}).status_code == 409
    assert client.get(expired_url, headers=other).json()["score"] == 0
    report = client.get("/admin/report", headers=admin).json()
    assert sorted(row["score"] for row in report) == [0, 1]
    assert client.post("/auth/logout", headers=student).status_code == 204
    assert client.get("/auth/me", headers=student).status_code == 401
