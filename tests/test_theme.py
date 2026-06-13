from __future__ import annotations

from savemyeye.theme import is_rtl, rtl_text, text_align


class TestIsRtl:
    def test_persian_is_rtl(self):
        assert is_rtl("Persian") is True

    def test_english_is_not_rtl(self):
        assert is_rtl("English") is False

    def test_unknown_language_is_not_rtl(self):
        assert is_rtl("French") is False

    def test_empty_string(self):
        assert is_rtl("") is False


class TestRtlText:
    def test_rtl_wraps_text(self):
        result = rtl_text("hello", rtl=True)
        assert result.startswith("\u202B")
        assert result.endswith("\u202C")
        assert "hello" in result

    def test_ltr_returns_unchanged(self):
        assert rtl_text("hello", rtl=False) == "hello"


class TestTextAlign:
    def test_rtl_alignment(self):
        anchor, sticky = text_align(rtl=True)
        assert anchor == "right"
        assert sticky == "e"

    def test_ltr_alignment(self):
        anchor, sticky = text_align(rtl=False)
        assert anchor == "left"
        assert sticky == "w"
