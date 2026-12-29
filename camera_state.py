
import sqlite3
from contextlib import closing
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "camera_state.db"


def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS camera_settings (
                    setting TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)


def get_camera_settings():
    initialize_database()

    with closing(get_connection()) as connection:
        rows = connection.execute(
            "SELECT setting, value FROM camera_settings"
        ).fetchall()

    settings = {
        "light": None,
        "image": None,
    }

    for row in rows:
        settings[row["setting"]] = row["value"]

    return settings


def save_camera_setting(setting: str, value: str):
    allowed_settings = {
        "light": {"on", "off", "auto"},
        "image": {"color", "bw", "auto"},
    }

    if setting not in allowed_settings:
        raise ValueError("Unsupported camera setting")

    if value not in allowed_settings[setting]:
        raise ValueError("Unsupported camera setting value")

    initialize_database()

    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                INSERT INTO camera_settings (setting, value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(setting) DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
            """, (setting, value))
