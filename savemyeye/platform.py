from __future__ import annotations

import ctypes
import sys
from pathlib import Path

try:
    import winreg
except ImportError:  # pragma: no cover - only used on Windows
    winreg = None

APP_ID = "miralai.savemyeye.v3"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_VALUE_NAME = "SaveMyEyeApp"


def configure_process() -> None:
    if not sys.platform.startswith("win"):
        return

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class StartupManager:
    @staticmethod
    def launch_command(entry_script: Path) -> str:
        if getattr(sys, "frozen", False):
            return f'"{Path(sys.executable).resolve()}"'

        python_executable = Path(sys.executable)
        pythonw_executable = python_executable.with_name("pythonw.exe")
        launcher = pythonw_executable if pythonw_executable.exists() else python_executable
        return f'"{launcher}" "{entry_script.resolve()}"'

    @staticmethod
    def is_enabled() -> bool:
        if winreg is None:
            return False
        try:
            registry = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)
            key = winreg.OpenKey(registry, RUN_KEY, 0, winreg.KEY_READ)
            try:
                winreg.QueryValueEx(key, STARTUP_VALUE_NAME)
                return True
            finally:
                winreg.CloseKey(key)
        except Exception:
            return False

    @staticmethod
    def set_enabled(enabled: bool, launch_command: str) -> None:
        if winreg is None:
            return
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_ALL_ACCESS)
        try:
            if enabled:
                winreg.SetValueEx(key, STARTUP_VALUE_NAME, 0, winreg.REG_SZ, launch_command)
            else:
                try:
                    winreg.DeleteValue(key, STARTUP_VALUE_NAME)
                except OSError:
                    pass
        finally:
            winreg.CloseKey(key)
