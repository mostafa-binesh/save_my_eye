from __future__ import annotations

import logging
from dataclasses import asdict, dataclass

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class Companion:
    id: int
    name: str
    light_image_path: str
    dark_image_path: str
    is_builtin: bool
    created_at: str

    @classmethod
    def from_row(cls, row) -> "Companion":
        return cls(
            id=int(row["id"]),
            name=str(row["name"]),
            light_image_path=str(row["light_image_path"]),
            dark_image_path=str(row["dark_image_path"]),
            is_builtin=bool(row["is_builtin"]),
            created_at=str(row["created_at"]),
        )


@dataclass(slots=True)
class Settings:
    language: str = "English"
    theme: str = "System"
    interval_mins: int = 20
    break_seconds: int = 20
    selected_companion: str = "Dino"

    @classmethod
    def from_dict(cls, data: dict | None) -> "Settings":
        if not isinstance(data, dict):
            return cls()
        try:
            interval_mins = max(1, int(data.get("interval_mins", cls.interval_mins)))
        except (ValueError, TypeError):
            logger.warning("Invalid interval_mins value %r, using default", data.get("interval_mins"))
            interval_mins = cls.interval_mins
        try:
            break_seconds = max(10, int(data.get("break_seconds", cls.break_seconds)))
        except (ValueError, TypeError):
            logger.warning("Invalid break_seconds value %r, using default", data.get("break_seconds"))
            break_seconds = cls.break_seconds
        return cls(
            language=str(data.get("language", cls.language)),
            theme=str(data.get("theme", cls.theme)),
            interval_mins=interval_mins,
            break_seconds=break_seconds,
            selected_companion=str(data.get("selected_companion", cls.selected_companion)),
        )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class SessionState:
    language: str
    theme: str
    interval_mins: int
    break_seconds: int
    selected_companion: str
    is_monitoring: bool = False
    is_on_break: bool = False
    session_deadline: float | None = None
    break_deadline: float | None = None
