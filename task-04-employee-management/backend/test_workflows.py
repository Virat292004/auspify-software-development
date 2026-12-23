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
    assert parsed.get_backend_name() == "postgresql" and parsed.database == "employees_test"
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


def test_transfer_and_department_retention(client):
    source = client.post("/departments", json={"name": "Engineering"}).json()["id"]
    target = client.post("/departments", json={"name": "Operations"}).json()["id"]
    data = dict(code=" eng-104 ", name="Leena Menon", email="LEENA@COMPANY.EXAMPLE.COM",
                department_id=source, designation="Backend Developer", joined="2025-07-07")
    added = client.post("/employees", json=data)
    assert added.status_code == 201
    url = f"/employees/{added.json()['id']}"
    assert added.json()["code"] == "ENG-104"
    assert added.json()["email"] == "leena@company.example.com"
    assert client.post("/employees", json={**data, "code": "ENG-105"}).status_code == 409
    before = client.get("/report").json()
    assert before["rows"][1]["total"] == 0
    assert client.put(url, json={**data, "department_id": target}).status_code == 200
    after = client.get("/report").json()
    assert after["rows"][0]["active"] == 0
    assert after["rows"][1]["active"] == 1
    assert before["totals"] == after["totals"]
    assert client.put(f"/departments/{target}", json={"name": "Platform"}).status_code == 200
    assert client.get("/report").json()["rows"][1]["department"] == "Platform"
    assert client.put(url, json={**data, "department_id": target, "active": False}).status_code == 200
    assert client.get("/employees", params={"department_id": target, "status": "inactive", "q": "leena"}).json()["total"] == 1
    assert client.delete(f"/departments/{target}").status_code == 409
    assert client.delete(url).status_code == 204
    assert client.delete(f"/departments/{target}").status_code == 204
