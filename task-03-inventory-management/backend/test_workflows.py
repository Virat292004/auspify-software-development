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
    assert parsed.get_backend_name() == "postgresql" and parsed.database == "inventory_test"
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


from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier


def test_concurrent_last_unit(client):
    added = client.post("/products", json=dict(
        sku="USB-1", name="USB cable", category="Cables", unit="pcs", reorder=1, opening=1,
    ))
    assert added.status_code == 201
    url = f"/products/{added.json()['id']}"
    gate = Barrier(2)

    def issue():
        gate.wait(timeout=10)
        return client.post(url + "/movements/issue", json=dict(
            quantity=1, day=date.today().isoformat(), note="Counter sale",
        )).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: issue(), range(2))) == [204, 409]
    assert client.get(url).json()["stock"] == 0
    report = client.get("/report").json()
    assert [row["kind"] for row in report["movements"]].count("issue") == 1
    assert report["stock"][0]["balance"] == 0
    assert client.get("/report", params={"end": date.today() - timedelta(days=1)}).json()["movements"] == []
    receipt = dict(quantity=0, day=date.today().isoformat(), note="Delivery")
    assert client.post(url + "/movements/receipt", json=receipt).status_code == 422
    assert client.post(url + "/archive").status_code == 204
    assert client.post(url + "/movements/receipt", json={**receipt, "quantity": 1}).status_code == 409
    assert len(client.get("/report").json()["movements"]) == 2
