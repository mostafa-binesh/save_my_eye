from __future__ import annotations

import pytest

from savemyeye.models import Companion, SessionState, Settings


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

class TestSettings:
    def test_defaults(self):
        s = Settings()
        assert s.language == "English"
        assert s.theme == "System"
        assert s.interval_mins == 20
        assert s.break_seconds == 20
        assert s.selected_companion == "Dino"

    def test_from_dict_none(self):
        s = Settings.from_dict(None)
        assert s == Settings()

    def test_from_dict_non_dict(self):
        s = Settings.from_dict("bad")
        assert s == Settings()

    def test_from_dict_empty(self):
        s = Settings.from_dict({})
        assert s == Settings()

    def test_from_dict_full(self):
        data = {
            "language": "Persian",
            "theme": "Dark",
            "interval_mins": 30,
            "break_seconds": 45,
            "selected_companion": "Batman",
        }
        s = Settings.from_dict(data)
        assert s.language == "Persian"
        assert s.theme == "Dark"
        assert s.interval_mins == 30
        assert s.break_seconds == 45
        assert s.selected_companion == "Batman"

    def test_from_dict_clamps_interval_mins(self):
        s = Settings.from_dict({"interval_mins": -5})
        assert s.interval_mins == 1

    def test_from_dict_clamps_break_seconds(self):
        s = Settings.from_dict({"break_seconds": 3})
        assert s.break_seconds == 10

    def test_to_dict_roundtrip(self):
        s = Settings(language="Persian", theme="Light", interval_mins=15, break_seconds=30, selected_companion="Duck")
        d = s.to_dict()
        assert d == {
            "language": "Persian",
            "theme": "Light",
            "interval_mins": 15,
            "break_seconds": 30,
            "selected_companion": "Duck",
        }
        assert Settings.from_dict(d) == s

    def test_from_dict_extra_keys_ignored(self):
        s = Settings.from_dict({"language": "English", "unknown_key": 99})
        assert s.language == "English"


# ---------------------------------------------------------------------------
# Companion
# ---------------------------------------------------------------------------

class TestCompanion:
    def test_from_row_dict_like(self):
        row = {
            "id": 1,
            "name": "Dino",
            "light_image_path": "dino_light.png",
            "dark_image_path": "dino_dark.png",
            "is_builtin": 1,
            "created_at": "2024-01-01T00:00:00",
        }
        c = Companion.from_row(row)
        assert c.id == 1
        assert c.name == "Dino"
        assert c.light_image_path == "dino_light.png"
        assert c.dark_image_path == "dino_dark.png"
        assert c.is_builtin is True
        assert c.created_at == "2024-01-01T00:00:00"

    def test_from_row_casts_types(self):
        row = {
            "id": "7",
            "name": 42,
            "light_image_path": 123,
            "dark_image_path": 456,
            "is_builtin": 0,
            "created_at": "ts",
        }
        c = Companion.from_row(row)
        assert c.id == 7
        assert isinstance(c.name, str)
        assert c.is_builtin is False


# ---------------------------------------------------------------------------
# SessionState
# ---------------------------------------------------------------------------

class TestSessionState:
    def test_defaults(self):
        ss = SessionState(
            language="English",
            theme="System",
            interval_mins=20,
            break_seconds=20,
            selected_companion="Dino",
        )
        assert ss.is_monitoring is False
        assert ss.is_on_break is False
        assert ss.session_deadline is None
        assert ss.break_deadline is None

    def test_mutability(self):
        ss = SessionState(
            language="English",
            theme="Dark",
            interval_mins=10,
            break_seconds=15,
            selected_companion="Duck",
        )
        ss.is_monitoring = True
        ss.session_deadline = 1234.5
        assert ss.is_monitoring is True
        assert ss.session_deadline == 1234.5
