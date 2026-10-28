from fastapi.testclient import TestClient

from cs2_market_parser.main import app

client = TestClient(app=app)


def test_health_check() -> None:
    responce = client.get("/health")

    assert responce.status_code == 200
    assert responce.json() == {"status": "ok"}