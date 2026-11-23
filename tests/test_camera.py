import httpx
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_get_camera_status():
    expected_data = {
        "status": "running",
        "timestamp": "2026-11-23T16:00:00+00:00",
    }

    with patch("main.get_status", new_callable=AsyncMock) as mock_status:
        mock_status.return_value = expected_data

        response = client.get("/api/camera/status")

    assert response.status_code == 200
    assert response.json() == expected_data
    mock_status.assert_awaited_once()


def test_camera_status_when_decoder_unavailable():
    with patch(
        "main.get_status",
        new_callable=AsyncMock,
        side_effect=httpx.ConnectError("Connection failed"),
    ):
        response = client.get("/api/camera/status")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Camera decoder is unavailable"
    }
