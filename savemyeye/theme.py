from __future__ import annotations

import tkinter.font as tkfont

WINDOW_BG = ("#F2F7FB", "#07111F")
CARD_BG = ("#FFFFFF", "#101827")
CARD_SOFT = ("#E9F4FF", "#122033")
CARD_MUTED = ("#F7FAFC", "#162235")
BORDER = ("#D7E3EF", "#243349")
TEXT = ("#122033", "#F8FAFC")
MUTED = ("#5C6B7A", "#A4B0C0")
ACCENT = "#0EA5E9"
ACCENT_HOVER = "#0284C7"
SUCCESS = "#22C55E"
SUCCESS_SOFT = ("#DCFCE7", "#123120")
WARNING = "#F59E0B"
WARNING_SOFT = ("#FEF3C7", "#36230A")
DANGER = "#EF4444"
DANGER_HOVER = "#DC2626"
DANGER_SOFT = ("#FEE2E2", "#3A1414")
BUTTON_TEXT = "#F8FAFC"


class FontBook:
    def __init__(self, root) -> None:
        self.root = root
        self._cache: dict[tuple[str, str], str] = {}

    def family(self, language: str, role: str = "body") -> str:
        cache_key = (language, role)
        if cache_key in self._cache:
            return self._cache[cache_key]

        if language == "Persian":
            choices = ["Vazirmatn", "IRANSans", "B Nazanin", "Tahoma", "Segoe UI"]
        elif role == "display":
            choices = ["Aptos Display", "SF Pro Display", "Segoe UI", "Arial"]
        else:
            choices = ["Aptos", "SF Pro Text", "Segoe UI", "Arial"]

        available = set(tkfont.families(self.root))
        family = next((name for name in choices if name in available), choices[-1])
        self._cache[cache_key] = family
        return family

    def font(self, language: str, size: int, weight: str = "normal", role: str = "body") -> tuple[str, int, str]:
        return (self.family(language, role), size, weight)


def is_rtl(language: str) -> bool:
    return language == "Persian"


def rtl_text(text: str, rtl: bool) -> str:
    return f"\u202B{text}\u202C" if rtl else text


def text_align(rtl: bool) -> tuple[str, str]:
    return ("right", "e") if rtl else ("left", "w")
