from __future__ import annotations

import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

# ---------------------------------------------------------------------------
# Stub out tkinter and GUI dependencies so tests run in headless environments
# without _tkinter compiled in.
# ---------------------------------------------------------------------------

_STUB_MODULES = [
    "_tkinter",
    "tkinter",
    "tkinter.filedialog",
    "tkinter.messagebox",
    "tkinter.font",
    "customtkinter",
    "PIL",
    "PIL.Image",
    "PIL.ImageTk",
]

for mod_name in _STUB_MODULES:
    if mod_name not in sys.modules:
        sys.modules[mod_name] = MagicMock()

# Ensure tkinter.font exposes a callable `families` so FontBook doesn't crash
tkfont_mock = sys.modules["tkinter.font"]
tkfont_mock.families = MagicMock(return_value=())

import pytest  # noqa: E402


@pytest.fixture
def tmp_data_dir(tmp_path: Path) -> Path:
    """Provide a temporary data directory with companion_images sub-dir."""
    data = tmp_path / "data"
    data.mkdir()
    (data / "companion_images").mkdir()
    return data
