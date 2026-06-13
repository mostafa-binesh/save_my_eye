from __future__ import annotations

import ctypes
import logging
import sys
from pathlib import Path

try:
    import winreg
except ImportError:  # pragma: no cover - only used on Windows
    winreg = None

logger = logging.getLogger(__name__)

APP_ID = "miralai.savemyeye.v3"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_VALUE_NAME = "SaveMyEyeApp"


def configure_process() -> None:
    if not sys.platform.startswith("win"):
        return

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        logger.debug("Could not set AppUserModelID", exc_info=True)

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        logger.debug("SetProcessDpiAwareness unavailable, trying fallback", exc_info=True)
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            logger.debug("DPI awareness could not be configured", exc_info=True)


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
        except OSError:
            return False
        except Exception:
            logger.warning("Unexpected error checking startup registry", exc_info=True)
            return False

    @staticmethod
    def set_enabled(enabled: bool, launch_command: str) -> None:
        if winreg is None:
            return
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_ALL_ACCESS)
        except OSError:
            logger.error("Cannot open startup registry key for writing", exc_info=True)
            return
        try:
            if enabled:
                winreg.SetValueEx(key, STARTUP_VALUE_NAME, 0, winreg.REG_SZ, launch_command)
            else:
                try:
                    winreg.DeleteValue(key, STARTUP_VALUE_NAME)
                except OSError:
                    logger.debug("Startup registry value did not exist, nothing to remove")
        except OSError:
            logger.error("Failed to update startup registry value", exc_info=True)
        finally:
            winreg.CloseKey(key)
