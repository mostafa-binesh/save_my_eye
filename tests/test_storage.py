from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from savemyeye.models import Companion, Settings
from savemyeye.storage import CompanionRepository, SettingsStore, StatsStore


# ---------------------------------------------------------------------------
# StatsStore
# ---------------------------------------------------------------------------

class TestStatsStore:
    def test_empty_file_returns_zeros(self, tmp_path: Path):
        store = StatsStore(tmp_path / "stats.json")
        completed, skipped = store.report_last_24h()
        assert completed == 0
        assert skipped == 0

    def test_log_and_report(self, tmp_path: Path):
        path = tmp_path / "stats.json"
        store = StatsStore(path)
        store.log("complete")
        store.log("complete")
        store.log("skip")
        completed, skipped = store.report_last_24h()
        assert completed == 2
        assert skipped == 1

    def test_old_events_excluded(self, tmp_path: Path):
        path = tmp_path / "stats.json"
        old_time = (datetime.now() - timedelta(hours=25)).isoformat()
        events = [{"time": old_time, "action": "complete"}]
        path.write_text(json.dumps(events), encoding="utf-8")
        store = StatsStore(path)
        completed, skipped = store.report_last_24h()
        assert completed == 0
        assert skipped == 0

    def test_corrupted_file_returns_empty(self, tmp_path: Path):
        path = tmp_path / "stats.json"
        path.write_text("NOT JSON!", encoding="utf-8")
        store = StatsStore(path)
        assert store.events == []

    def test_malformed_event_skipped(self, tmp_path: Path):
        path = tmp_path / "stats.json"
        events = [
            {"time": datetime.now().isoformat(), "action": "complete"},
            {"bad_key": "no time"},
            {"time": "not-a-date", "action": "skip"},
        ]
        path.write_text(json.dumps(events), encoding="utf-8")
        store = StatsStore(path)
        completed, skipped = store.report_last_24h()
        assert completed == 1
        assert skipped == 0

    def test_persistence(self, tmp_path: Path):
        path = tmp_path / "stats.json"
        store1 = StatsStore(path)
        store1.log("complete")

        store2 = StatsStore(path)
        completed, _ = store2.report_last_24h()
        assert completed == 1


# ---------------------------------------------------------------------------
# SettingsStore
# ---------------------------------------------------------------------------

class TestSettingsStore:
    def test_load_missing_file(self, tmp_path: Path):
        store = SettingsStore(tmp_path / "settings.json")
        s = store.load()
        assert s == Settings()

    def test_save_and_load_roundtrip(self, tmp_path: Path):
        path = tmp_path / "settings.json"
        store = SettingsStore(path)
        settings = Settings(language="Persian", theme="Dark", interval_mins=15, break_seconds=30, selected_companion="Duck")
        store.save(settings)
        loaded = store.load()
        assert loaded == settings

    def test_load_corrupted_file(self, tmp_path: Path):
        path = tmp_path / "settings.json"
        path.write_text("{{{bad json", encoding="utf-8")
        store = SettingsStore(path)
        assert store.load() == Settings()

    def test_load_partial_data(self, tmp_path: Path):
        path = tmp_path / "settings.json"
        path.write_text('{"language": "Persian"}', encoding="utf-8")
        store = SettingsStore(path)
        s = store.load()
        assert s.language == "Persian"
        assert s.theme == "System"


# ---------------------------------------------------------------------------
# CompanionRepository
# ---------------------------------------------------------------------------

BUILTINS = {
    "Dino": {"light": "dino_light.png", "dark": "dino_dark.png"},
    "Sheep": {"light": "sheep_light.webp", "dark": "sheep_dark.jpg"},
}


class TestCompanionRepository:
    def _make_repo(self, tmp_path: Path) -> CompanionRepository:
        db = tmp_path / "test.sqlite3"
        img_dir = tmp_path / "imgs"
        img_dir.mkdir(exist_ok=True)
        return CompanionRepository(db_path=db, image_dir=img_dir, builtins=BUILTINS)

    def test_initialize_creates_builtins(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        companions = repo.list_companions()
        names = {c.name for c in companions}
        assert "Dino" in names
        assert "Sheep" in names
        assert all(c.is_builtin for c in companions)

    def test_initialize_idempotent(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        repo.initialize()
        companions = repo.list_companions()
        assert len(companions) == 2

    def test_create_companion(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        source_img = tmp_path / "custom.png"
        source_img.write_bytes(b"\x89PNG fake")
        companion = repo.create_companion("MyBuddy", str(source_img))
        assert companion.name == "MyBuddy"
        assert companion.is_builtin is False
        assert Path(companion.light_image_path).exists()

    def test_create_companion_appears_in_list(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        source_img = tmp_path / "custom.png"
        source_img.write_bytes(b"\x89PNG fake")
        repo.create_companion("NewOne", str(source_img))
        companions = repo.list_companions()
        names = {c.name for c in companions}
        assert "NewOne" in names

    def test_update_companion_name_only(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        source_img = tmp_path / "custom.png"
        source_img.write_bytes(b"\x89PNG fake")
        companion = repo.create_companion("Old", str(source_img))
        updated = repo.update_companion(companion, name="New")
        assert updated.name == "New"
        assert updated.id == companion.id

    def test_update_companion_with_new_image(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        img1 = tmp_path / "img1.png"
        img1.write_bytes(b"\x89PNG one")
        companion = repo.create_companion("Buddy", str(img1))
        old_image = companion.light_image_path

        img2 = tmp_path / "img2.png"
        img2.write_bytes(b"\x89PNG two")
        updated = repo.update_companion(companion, name="Buddy", image_source=str(img2))
        assert updated.light_image_path != old_image
        assert Path(updated.light_image_path).exists()

    def test_delete_companion(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        source_img = tmp_path / "custom.png"
        source_img.write_bytes(b"\x89PNG fake")
        companion = repo.create_companion("ToDelete", str(source_img))
        image_path = Path(companion.light_image_path)
        assert image_path.exists()

        repo.delete_companion(companion)
        companions = repo.list_companions()
        names = {c.name for c in companions}
        assert "ToDelete" not in names
        assert not image_path.exists()

    def test_delete_managed_file_ignores_relative_paths(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        repo._delete_managed_file("relative/path.png")

    def test_delete_managed_file_ignores_outside_image_dir(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        outside = tmp_path / "outside.png"
        outside.write_bytes(b"data")
        repo._delete_managed_file(str(outside))
        assert outside.exists()

    def test_list_companions_order(self, tmp_path: Path):
        repo = self._make_repo(tmp_path)
        source_img = tmp_path / "custom.png"
        source_img.write_bytes(b"\x89PNG fake")
        repo.create_companion("ZCustom", str(source_img))
        companions = repo.list_companions()
        builtin_indices = [i for i, c in enumerate(companions) if c.is_builtin]
        custom_indices = [i for i, c in enumerate(companions) if not c.is_builtin]
        if builtin_indices and custom_indices:
            assert max(builtin_indices) < min(custom_indices)
