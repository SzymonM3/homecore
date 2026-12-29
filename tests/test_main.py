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



def test_get_saved_camera_settings(monkeypatch):
    expected_settings = {
        "light": "auto",
        "image": "bw",
    }

    monkeypatch.setattr(
        "main.get_camera_settings",
        lambda: expected_settings,
    )

    response = client.get("/api/camera/settings")

    assert response.status_code == 200
    assert response.json() == expected_settings


def test_camera_setting_command_is_saved(monkeypatch):
    received_commands = []
    saved_settings = []

    async def fake_send_command(command):
        received_commands.append(command)

    def fake_save_setting(setting, value):
        saved_settings.append((setting, value))

    monkeypatch.setattr("main.send_command", fake_send_command)
    monkeypatch.setattr("main.save_camera_setting", fake_save_setting)

    response = client.post("/api/camera/command/light/on")

    assert response.status_code == 200
    assert received_commands == ["/api/light/on"]
    assert saved_settings == [("light", "on")]


def test_ptz_and_flip_commands_do_not_save_settings(monkeypatch):
    saved_settings = []

    async def fake_send_command(command):
        pass

    def fake_save_setting(setting, value):
        saved_settings.append((setting, value))

    monkeypatch.setattr("main.send_command", fake_send_command)
    monkeypatch.setattr("main.save_camera_setting", fake_save_setting)

    ptz_response = client.post("/api/camera/command/ptz/left")
    flip_response = client.post("/api/camera/command/image/flip")

    assert ptz_response.status_code == 200
    assert flip_response.status_code == 200
    assert saved_settings == []
