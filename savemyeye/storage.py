from __future__ import annotations

import json
import logging
import shutil
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from .models import Companion, Settings

logger = logging.getLogger(__name__)


class StatsStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.events = self._load()

    def _load(self) -> list[dict[str, str]]:
        if not self.path.exists():
            return []
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            logger.warning("Corrupted stats file at %s, starting fresh", self.path, exc_info=True)
            return []

    def _save(self) -> None:
        try:
            self.path.write_text(json.dumps(self.events, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            logger.error("Failed to write stats file at %s", self.path, exc_info=True)

    def log(self, action: str) -> None:
        self.events.append({"time": datetime.now().isoformat(), "action": action})
        self._save()

    def report_last_24h(self) -> tuple[int, int]:
        now = datetime.now()
        day_ago = now - timedelta(hours=24)
        recent_events = []
        for event in self.events:
            try:
                event_time = datetime.fromisoformat(event["time"])
            except (KeyError, TypeError, ValueError):
                continue
            if event_time > day_ago:
                recent_events.append(event)
        completed = sum(1 for event in recent_events if event.get("action") == "complete")
        skipped = sum(1 for event in recent_events if event.get("action") == "skip")
        return completed, skipped


class SettingsStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> Settings:
        if not self.path.exists():
            return Settings()
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            logger.warning("Corrupted settings file at %s, using defaults", self.path, exc_info=True)
            return Settings()
        return Settings.from_dict(payload)

    def save(self, settings: Settings) -> None:
        try:
            self.path.write_text(json.dumps(settings.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            logger.error("Failed to write settings file at %s", self.path, exc_info=True)


class CompanionRepository:
    def __init__(self, db_path: Path, image_dir: Path, builtins: dict[str, dict[str, str]]) -> None:
        self.db_path = db_path
        self.image_dir = image_dir
        self.builtins = builtins
        self.image_dir.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS companions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    light_image_path TEXT NOT NULL,
                    dark_image_path TEXT NOT NULL,
                    is_builtin INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            for name, paths in self.builtins.items():
                connection.execute(
                    """
                    INSERT OR IGNORE INTO companions
                        (name, light_image_path, dark_image_path, is_builtin, created_at)
                    VALUES (?, ?, ?, 1, ?)
                    """,
                    (name, paths["light"], paths["dark"], datetime.now().isoformat()),
                )

    def list_companions(self) -> list[Companion]:
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT id, name, light_image_path, dark_image_path, is_builtin, created_at
                FROM companions
                ORDER BY is_builtin DESC, name COLLATE NOCASE
                """
            ).fetchall()
        return [Companion.from_row(row) for row in rows]

    def create_companion(self, name: str, image_source: str) -> Companion:
        image_path = self._copy_image(image_source)
        created_at = datetime.now().isoformat()
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO companions
                    (name, light_image_path, dark_image_path, is_builtin, created_at)
                VALUES (?, ?, ?, 0, ?)
                """,
                (name, image_path, image_path, created_at),
            )
        return Companion(
            id=int(cursor.lastrowid),
            name=name,
            light_image_path=image_path,
            dark_image_path=image_path,
            is_builtin=False,
            created_at=created_at,
        )

    def update_companion(self, companion: Companion, name: str, image_source: str | None = None) -> Companion:
        light_image_path = companion.light_image_path
        dark_image_path = companion.dark_image_path

        if image_source:
            new_image_path = self._copy_image(image_source)
            light_image_path = new_image_path
            dark_image_path = new_image_path

        with self.connect() as connection:
            connection.execute(
                """
                UPDATE companions
                SET name = ?, light_image_path = ?, dark_image_path = ?
                WHERE id = ?
                """,
                (name, light_image_path, dark_image_path, companion.id),
            )

        if image_source:
            self._delete_managed_file(companion.light_image_path)
            if companion.dark_image_path != companion.light_image_path:
                self._delete_managed_file(companion.dark_image_path)

        return Companion(
            id=companion.id,
            name=name,
            light_image_path=light_image_path,
            dark_image_path=dark_image_path,
            is_builtin=companion.is_builtin,
            created_at=companion.created_at,
        )

    def delete_companion(self, companion: Companion) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM companions WHERE id = ?", (companion.id,))
        self._delete_managed_file(companion.light_image_path)
        if companion.dark_image_path != companion.light_image_path:
            self._delete_managed_file(companion.dark_image_path)

    def _copy_image(self, source_path: str) -> str:
        source = Path(source_path)
        if not source.exists():
            raise FileNotFoundError(f"Companion image not found: {source}")
        extension = source.suffix.lower() or ".png"
        target = self.image_dir / f"{uuid.uuid4().hex}{extension}"
        try:
            shutil.copy2(source, target)
        except OSError as exc:
            raise OSError(f"Failed to copy companion image to {target}") from exc
        return str(target)

    def _delete_managed_file(self, image_path: str) -> None:
        path = Path(image_path)
        if not path.is_absolute():
            return
        try:
            resolved_path = path.resolve()
            resolved_image_dir = self.image_dir.resolve()
        except FileNotFoundError:
            return
        if resolved_path.is_relative_to(resolved_image_dir) and resolved_path.exists():
            resolved_path.unlink()
