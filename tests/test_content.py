from __future__ import annotations

from savemyeye.content import (
    BREAK_MESSAGES,
    BUILTIN_COMPANIONS,
    DEFAULT_COMPANION,
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    TRANSLATIONS,
)


class TestContentIntegrity:
    def test_default_language_in_supported(self):
        assert DEFAULT_LANGUAGE in SUPPORTED_LANGUAGES

    def test_supported_languages_non_empty(self):
        assert len(SUPPORTED_LANGUAGES) >= 1

    def test_translations_keys_match_supported_languages(self):
        assert set(TRANSLATIONS.keys()) == set(SUPPORTED_LANGUAGES)

    def test_all_languages_have_same_translation_keys(self):
        reference_keys = set(TRANSLATIONS[DEFAULT_LANGUAGE].keys())
        for lang, table in TRANSLATIONS.items():
            assert set(table.keys()) == reference_keys, (
                f"Language '{lang}' has mismatched keys vs '{DEFAULT_LANGUAGE}'"
            )

    def test_break_messages_exist_for_each_language(self):
        for lang in SUPPORTED_LANGUAGES:
            assert lang in BREAK_MESSAGES, f"Missing break messages for '{lang}'"
            assert len(BREAK_MESSAGES[lang]) > 0

    def test_default_companion_in_builtins(self):
        assert DEFAULT_COMPANION in BUILTIN_COMPANIONS

    def test_builtin_companions_have_light_and_dark(self):
        for name, paths in BUILTIN_COMPANIONS.items():
            assert "light" in paths, f"'{name}' missing 'light' image"
            assert "dark" in paths, f"'{name}' missing 'dark' image"

    def test_builtin_companion_image_paths_non_empty(self):
        for name, paths in BUILTIN_COMPANIONS.items():
            assert paths["light"], f"'{name}' has empty light path"
            assert paths["dark"], f"'{name}' has empty dark path"

    def test_at_least_one_builtin_companion(self):
        assert len(BUILTIN_COMPANIONS) >= 1
