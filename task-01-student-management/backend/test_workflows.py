import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url


@pytest.fixture
def client(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run the PostgreSQL integration test.")
    parsed = make_url(url)
    assert parsed.get_backend_name() == "postgresql" and parsed.database == "students_test"
    monkeypatch.setenv("DATABASE_URL", url)

    from main import Base, app, engine

    assert engine.url == parsed
    Base.metadata.create_all(engine)
    try:
        with TestClient(app) as api:
            yield api
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_register(client):
    data = dict(roll="CSE001", name="Mira Rao", email="mira@college.example.com",
                department="Computer Science", semester=4, enrolled="2025-08-04")
    added = client.post("/students", json=data)
    assert added.status_code == 201
    url = f"/students/{added.json()['id']}"
    duplicate = client.post("/students", json={**data, "roll": " cse001 "})
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"][0]["loc"][-1] == "roll"
    assert client.put(url, json={**data, "roll": "cse099"}).status_code == 200
    assert client.get(url).json()["roll"] == "CSE099"
    filters = dict(q="rao", department="Computer Science", semester=4)
    assert len(client.get("/students", params=filters).json()) == 1
    assert client.get("/students", params={**filters, "semester": 3}).json() == []
    assert client.post("/students", json={**data, "semester": 9}).status_code == 422
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
