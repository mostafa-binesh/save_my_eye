from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

from savemyeye.platform import StartupManager, configure_process


class TestConfigureProcess:
    @patch.object(sys, "platform", "linux")
    def test_noop_on_non_windows(self):
        configure_process()


class TestStartupManager:
    def test_launch_command_non_frozen(self):
        cmd = StartupManager.launch_command(Path("/app/SaveMyEye.py"))
        assert "SaveMyEye.py" in cmd
        assert sys.executable in cmd or "python" in cmd.lower()

    @patch("sys.frozen", True, create=True)
    def test_launch_command_frozen(self):
        cmd = StartupManager.launch_command(Path("/app/SaveMyEye.py"))
        exe = str(Path(sys.executable).resolve())
        assert exe in cmd

    def test_is_enabled_returns_false_without_winreg(self):
        with patch("savemyeye.platform.winreg", None):
            assert StartupManager.is_enabled() is False

    def test_set_enabled_noop_without_winreg(self):
        with patch("savemyeye.platform.winreg", None):
            StartupManager.set_enabled(True, "cmd")
            StartupManager.set_enabled(False, "cmd")
