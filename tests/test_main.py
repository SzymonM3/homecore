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


def test_camera_command(monkeypatch):
    received_commands = []

    async def fake_send_command(command):
        received_commands.append(command)

    monkeypatch.setattr("main.send_command", fake_send_command)

    response = client.post("/api/camera/command/ptz/stop")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "command": "ptz/stop",
    }
    assert received_commands == ["/api/ptz/stop"]


def test_camera_command_rejects_unknown_command(monkeypatch):
    received_commands = []

    async def fake_send_command(command):
        if command != "/api/ptz/stop":
            raise ValueError("Unsupported camera command")

        received_commands.append(command)

    monkeypatch.setattr("main.send_command", fake_send_command)

    response = client.post("/api/camera/command/unknown")

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Unsupported camera command",
    }
    assert received_commands == []
