from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_get_status():
    response = client.get("/api/status")

    assert response.status_code == 200
    assert response.json() == {
        "system": "HomeCore",
        "status": "online",
        "version": "0.1.0",
    }
