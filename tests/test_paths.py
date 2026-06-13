from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

from savemyeye.paths import APP_NAME, AppPaths


class TestAppPathsDetect:
    def test_detect_non_frozen(self):
        paths = AppPaths.detect()
        assert paths.base_dir.is_dir()
        assert paths.resource_dir.is_dir()
        assert paths.data_dir.name == APP_NAME

    def test_detect_resource_dir_equals_base_when_not_frozen(self):
        paths = AppPaths.detect()
        assert paths.resource_dir == paths.base_dir

    @patch.object(sys, "platform", "linux")
    def test_detect_linux_data_dir(self):
        paths = AppPaths.detect()
        assert APP_NAME in str(paths.data_dir)

    @patch.object(sys, "platform", "win32")
    def test_detect_windows_data_dir(self, tmp_path):
        with patch.dict("os.environ", {"LOCALAPPDATA": str(tmp_path)}):
            paths = AppPaths.detect()
            assert paths.data_dir == tmp_path / APP_NAME


class TestAppPathsEnsureDataDirs:
    def test_ensure_creates_directories(self, tmp_path):
        data_dir = tmp_path / "data"
        companion_dir = data_dir / "companion_images"
        paths = AppPaths(
            base_dir=tmp_path,
            resource_dir=tmp_path,
            data_dir=data_dir,
            settings_file=data_dir / "settings.json",
            stats_file=data_dir / "stats.json",
            db_file=data_dir / "db.sqlite3",
            companion_image_dir=companion_dir,
        )
        paths.ensure_data_dirs()
        assert data_dir.is_dir()
        assert companion_dir.is_dir()

    def test_ensure_idempotent(self, tmp_path):
        data_dir = tmp_path / "data"
        companion_dir = data_dir / "companion_images"
        paths = AppPaths(
            base_dir=tmp_path,
            resource_dir=tmp_path,
            data_dir=data_dir,
            settings_file=data_dir / "settings.json",
            stats_file=data_dir / "stats.json",
            db_file=data_dir / "db.sqlite3",
            companion_image_dir=companion_dir,
        )
        paths.ensure_data_dirs()
        paths.ensure_data_dirs()
        assert data_dir.is_dir()


class TestResourcePath:
    def test_resource_path_relative(self, tmp_path):
        paths = AppPaths(
            base_dir=tmp_path,
            resource_dir=tmp_path,
            data_dir=tmp_path,
            settings_file=tmp_path / "s.json",
            stats_file=tmp_path / "st.json",
            db_file=tmp_path / "db.sqlite3",
            companion_image_dir=tmp_path / "imgs",
        )
        result = paths.resource_path("images/logo.png")
        assert result == tmp_path / "images" / "logo.png"


class TestRuntimeImagePath:
    def test_relative_path(self, tmp_path):
        paths = AppPaths(
            base_dir=tmp_path,
            resource_dir=tmp_path / "res",
            data_dir=tmp_path,
            settings_file=tmp_path / "s.json",
            stats_file=tmp_path / "st.json",
            db_file=tmp_path / "db.sqlite3",
            companion_image_dir=tmp_path / "imgs",
        )
        result = paths.runtime_image_path("logo.png")
        assert result == tmp_path / "res" / "logo.png"

    def test_absolute_path_returned_as_is(self, tmp_path):
        paths = AppPaths(
            base_dir=tmp_path,
            resource_dir=tmp_path / "res",
            data_dir=tmp_path,
            settings_file=tmp_path / "s.json",
            stats_file=tmp_path / "st.json",
            db_file=tmp_path / "db.sqlite3",
            companion_image_dir=tmp_path / "imgs",
        )
        absolute = Path("/some/absolute/image.png")
        result = paths.runtime_image_path(str(absolute))
        assert result == absolute
