from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "SaveMyEye"


@dataclass(frozen=True, slots=True)
class AppPaths:
    base_dir: Path
    resource_dir: Path
    data_dir: Path
    settings_file: Path
    stats_file: Path
    db_file: Path
    companion_image_dir: Path

    @classmethod
    def detect(cls) -> "AppPaths":
        if getattr(sys, "frozen", False):
            base_dir = Path(sys.executable).resolve().parent
        else:
            base_dir = Path(__file__).resolve().parent.parent

        resource_dir = Path(getattr(sys, "_MEIPASS", base_dir))
        if sys.platform.startswith("win"):
            data_root = Path(os.environ.get("LOCALAPPDATA", base_dir))
        else:
            data_root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        data_dir = data_root / APP_NAME

        return cls(
            base_dir=base_dir,
            resource_dir=resource_dir,
            data_dir=data_dir,
            settings_file=data_dir / "settings.json",
            stats_file=data_dir / "stats.json",
            db_file=data_dir / "savemyeye.sqlite3",
            companion_image_dir=data_dir / "companion_images",
        )

    def ensure_data_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.companion_image_dir.mkdir(parents=True, exist_ok=True)

    def resource_path(self, relative_path: str | Path) -> Path:
        return self.resource_dir / Path(relative_path)

    def runtime_image_path(self, image_path: str | Path) -> Path:
        path = Path(image_path)
        if path.is_absolute():
            return path
        resolved = self.resource_path(path).resolve()
        if not resolved.is_relative_to(self.resource_dir.resolve()):
            raise ValueError(f"Image path escapes resource directory: {image_path}")
        return resolved
