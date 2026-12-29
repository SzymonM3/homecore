
import pytest

import camera_state


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setattr(camera_state, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        camera_state,
        "DB_PATH",
        tmp_path / "camera_state.db",
    )


def test_default_camera_settings(temporary_database):
    settings = camera_state.get_camera_settings()

    assert settings == {
        "light": None,
        "image": None,
    }


def test_save_and_read_camera_settings(temporary_database):
    camera_state.save_camera_setting("light", "auto")
    camera_state.save_camera_setting("image", "bw")

    settings = camera_state.get_camera_settings()

    assert settings == {
        "light": "auto",
        "image": "bw",
    }


def test_update_existing_camera_setting(temporary_database):
    camera_state.save_camera_setting("light", "on")
    camera_state.save_camera_setting("light", "off")

    settings = camera_state.get_camera_settings()

    assert settings["light"] == "off"


def test_reject_invalid_setting(temporary_database):
    with pytest.raises(ValueError):
        camera_state.save_camera_setting("unknown", "value")


def test_reject_invalid_setting_value(temporary_database):
    with pytest.raises(ValueError):
        camera_state.save_camera_setting("light", "invalid")
