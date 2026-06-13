from __future__ import annotations

import logging
import math
import random
import sqlite3
import sys
import time
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageTk

from .assets import ImageStore
from .content import (
    BREAK_MESSAGES,
    BUILTIN_COMPANIONS,
    DEFAULT_COMPANION,
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    TRANSLATIONS,
)
from .models import Companion, SessionState, Settings
from .paths import AppPaths
from .platform import StartupManager, configure_process
from .storage import CompanionRepository, SettingsStore, StatsStore
from .theme import (
    ACCENT,
    ACCENT_HOVER,
    BORDER,
    BUTTON_TEXT,
    CARD_BG,
    CARD_MUTED,
    CARD_SOFT,
    DANGER,
    DANGER_HOVER,
    FontBook,
    MUTED,
    SUCCESS,
    SUCCESS_SOFT,
    TEXT,
    WARNING,
    WARNING_SOFT,
    WINDOW_BG,
    is_rtl,
    rtl_text,
    text_align,
)

logger = logging.getLogger(__name__)

WINDOW_TITLE = "Save My Eye"
CONTACT_EMAIL = "miralaienegar@gmail.com"
TIMER_TICK_MS = 250


class SaveMyEyeApp(ctk.CTk):
    def __init__(self) -> None:
        self.paths = AppPaths.detect()
        self.paths.ensure_data_dirs()
        self.settings_store = SettingsStore(self.paths.settings_file)
        self.stats_store = StatsStore(self.paths.stats_file)
        self.companion_repository = CompanionRepository(
            db_path=self.paths.db_file,
            image_dir=self.paths.companion_image_dir,
            builtins=BUILTIN_COMPANIONS,
        )

        settings = self._normalize_settings(self.settings_store.load())
        self.session_state = SessionState(
            language=settings.language,
            theme=settings.theme,
            interval_mins=settings.interval_mins,
            break_seconds=settings.break_seconds,
            selected_companion=settings.selected_companion,
        )

        self.timer_after_id: str | None = None
        self.break_after_id: str | None = None
        self.break_overlay: ctk.CTkToplevel | None = None
        self.break_counter_label = None
        self.ani_btn = None
        self.tk_icon = None
        self.rebuilding_ui = False
        self.editing_companion_id: int | None = None
        self.form_image_path: str | None = None

        super().__init__()

        self.fonts = FontBook(self)
        self.images = ImageStore(self.paths)
        self.companions = self.companion_repository.list_companions()
        self._ensure_selected_companion_exists()
        self.logo_image = self._load_logo_image()

        self.title(WINDOW_TITLE)
        self.geometry("1120x630")
        self.resizable(False, False)
        self.configure(fg_color=WINDOW_BG)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        ctk.set_appearance_mode(self.session_state.theme.lower())
        self.setup_ui()
        self.after(0, self.set_app_icon)

        if StartupManager.is_enabled():
            self.after(700, self.start_monitoring)

    def _normalize_settings(self, settings: Settings) -> Settings:
        settings.language = settings.language if settings.language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
        settings.theme = settings.theme if settings.theme in {"System", "Dark", "Light"} else "System"
        settings.interval_mins = max(1, min(60, int(settings.interval_mins)))
        settings.break_seconds = max(10, min(120, int(settings.break_seconds)))
        settings.selected_companion = settings.selected_companion or DEFAULT_COMPANION
        return settings

    def _ensure_selected_companion_exists(self) -> None:
        names = {companion.name for companion in self.companions}
        if not self.companions:
            raise RuntimeError("No companions are available.")
        if self.session_state.selected_companion not in names:
            self.session_state.selected_companion = self.companions[0].name
            self.persist_settings()

    def _load_logo_image(self):
        try:
            return self.images.themed("logo_light.png", "logo_dark.png", (90, 90))
        except Exception:
            logger.warning("Could not load logo image", exc_info=True)
            return None

    def copy(self, key: str, default: str = "") -> str:
        language_table = TRANSLATIONS.get(self.session_state.language, TRANSLATIONS[DEFAULT_LANGUAGE])
        default_table = TRANSLATIONS[DEFAULT_LANGUAGE]
        return language_table.get(key, default_table.get(key, default))

    def is_rtl(self) -> bool:
        return is_rtl(self.session_state.language)

    def rtl(self, text: str) -> str:
        return rtl_text(text, self.is_rtl())

    def align(self) -> tuple[str, str]:
        return text_align(self.is_rtl())

    def ui_font(self, size: int, weight: str = "normal", role: str = "body"):
        return self.fonts.font(self.session_state.language, size, weight, role)

    def format_value_with_unit(self, value: int, unit: str) -> str:
        return self.rtl(f"{int(value)} {unit}")

    @staticmethod
    def format_clock(total_seconds: float) -> str:
        seconds = max(0, int(total_seconds))
        minutes, seconds = divmod(seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"

    def persist_settings(self) -> None:
        try:
            self.settings_store.save(
                Settings(
                    language=self.session_state.language,
                    theme=self.session_state.theme,
                    interval_mins=self.session_state.interval_mins,
                    break_seconds=self.session_state.break_seconds,
                    selected_companion=self.session_state.selected_companion,
                )
            )
        except Exception:
            logger.error("Failed to persist settings", exc_info=True)

    def set_app_icon(self) -> None:
        icon_ico_path = self.paths.resource_path("icon.ico")
        icon_png_path = self.paths.resource_path("icon.png")

        if sys.platform.startswith("win") and icon_ico_path.exists():
            try:
                self.iconbitmap(default=str(icon_ico_path))
                return
            except Exception:
                logger.warning("Failed to set .ico icon from %s", icon_ico_path, exc_info=True)

        if icon_png_path.exists():
            try:
                with Image.open(icon_png_path) as image:
                    self.tk_icon = ImageTk.PhotoImage(image.copy())
                self.iconphoto(True, self.tk_icon)
            except Exception:
                logger.warning("Failed to set .png icon from %s", icon_png_path, exc_info=True)

    def on_close(self) -> None:
        self.cancel_timer_job()
        self.cancel_break_job()
        self.destroy_break_overlay()
        self.destroy()

    def widget_is_alive(self, widget) -> bool:
        try:
            return widget is not None and bool(widget.winfo_exists())
        except Exception:
            return False

    def attr_widget_is_alive(self, attr_name: str) -> bool:
        return hasattr(self, attr_name) and self.widget_is_alive(getattr(self, attr_name))

    def refresh_companions(self) -> None:
        self.companions = self.companion_repository.list_companions()
        self._ensure_selected_companion_exists()

    def get_selected_companion(self) -> Companion:
        for companion in self.companions:
            if companion.name == self.session_state.selected_companion:
                return companion
        return self.companions[0]

    def get_editing_companion(self) -> Companion | None:
        if self.editing_companion_id is None:
            return None
        return next((companion for companion in self.companions if companion.id == self.editing_companion_id), None)

    def get_companion_image(self, companion: Companion | None = None, size: tuple[int, int] = (160, 160)):
        companion = companion or self.get_selected_companion()
        try:
            if companion.light_image_path == companion.dark_image_path:
                return self.images.single(companion.light_image_path, size)
            return self.images.themed(companion.light_image_path, companion.dark_image_path, size)
        except Exception:
            logger.warning("Failed to load image for companion %r", companion.name, exc_info=True)
            return None

    def refresh_stats(self) -> None:
        completed, skipped = self.stats_store.report_last_24h()
        for completed_attr, skipped_attr in (
            ("dashboard_done_value_label", "dashboard_skip_value_label"),
            ("stats_done_value_label", "stats_skip_value_label"),
        ):
            if self.attr_widget_is_alive(completed_attr) and self.attr_widget_is_alive(skipped_attr):
                getattr(self, completed_attr).configure(text=str(completed))
                getattr(self, skipped_attr).configure(text=str(skipped))

    def get_focus_remaining(self) -> int:
        if self.session_state.session_deadline is None:
            return self.session_state.interval_mins * 60
        return max(0, math.ceil(self.session_state.session_deadline - time.monotonic()))

    def get_break_remaining(self) -> int:
        if self.session_state.break_deadline is None:
            return self.session_state.break_seconds
        return max(0, math.ceil(self.session_state.break_deadline - time.monotonic()))

    def build_status_text(self) -> tuple[str, tuple[str, str], str]:
        if self.session_state.is_on_break:
            return self.copy("status_break"), WARNING_SOFT, WARNING
        if self.session_state.is_monitoring:
            return self.copy("status_focus"), SUCCESS_SOFT, SUCCESS
        return self.copy("status_idle"), CARD_SOFT, ACCENT

    def build_badge_text(self) -> str:
        if self.session_state.is_on_break:
            return self.copy("badge_break")
        if self.session_state.is_monitoring:
            return self.copy("badge_focus")
        return self.copy("badge_idle")

    def update_timer_value(self) -> None:
        if not self.attr_widget_is_alive("timer_value_label"):
            return
        if self.session_state.is_on_break:
            timer_text = self.format_clock(self.get_break_remaining())
        elif self.session_state.is_monitoring:
            timer_text = self.format_clock(self.get_focus_remaining())
        else:
            timer_text = self.format_clock(self.session_state.interval_mins * 60)
        self.timer_value_label.configure(text=timer_text)

    def refresh_active_companion_widgets(self) -> None:
        companion = self.get_selected_companion()
        image = self.get_companion_image(companion, size=(118, 118))
        self.active_companion_image = image
        if self.attr_widget_is_alive("active_companion_name_label"):
            self.active_companion_name_label.configure(text=self.rtl(companion.name))
        if self.attr_widget_is_alive("active_companion_image_label"):
            self.active_companion_image_label.configure(image=image, text="" if image else companion.name)

    def sync_companion_selectors(self) -> None:
        if self.attr_widget_is_alive("companion_select_menu"):
            self.companion_select_menu.set(self.session_state.selected_companion)
        if self.attr_widget_is_alive("settings_companion_menu"):
            self.settings_companion_menu.set(self.session_state.selected_companion)

    def refresh_dashboard(self) -> None:
        if self.rebuilding_ui or not self.attr_widget_is_alive("timer_value_label"):
            return

        status_text, status_bg, status_text_color = self.build_status_text()
        self.hero_badge.configure(text=self.rtl(self.build_badge_text()))
        self.title_label.configure(text=self.rtl(self.copy("app_title")))
        self.hero_title_label.configure(text=self.rtl(self.copy("hero_title")))
        self.hero_subtitle_label.configure(text=self.rtl(self.copy("hero_subtitle")))
        self.timer_heading_label.configure(text=self.rtl(self.copy("timer_title")))
        self.timer_hint_label.configure(text=self.rtl(self.copy("timer_hint")))
        self.status_pill.configure(text=self.rtl(status_text), fg_color=status_bg, text_color=status_text_color)
        self.summary_focus_value.configure(text=self.format_value_with_unit(self.session_state.interval_mins, self.copy("minutes")))
        self.summary_break_value.configure(text=self.format_value_with_unit(self.session_state.break_seconds, self.copy("seconds")))
        self.summary_friend_value.configure(text=self.rtl(self.session_state.selected_companion))
        self.update_timer_value()
        self.update_button_style()
        self.refresh_stats()
        self.refresh_active_companion_widgets()
        self.sync_companion_selectors()

    def cancel_timer_job(self) -> None:
        if self.timer_after_id:
            try:
                self.after_cancel(self.timer_after_id)
            except Exception:
                logger.debug("Could not cancel timer job", exc_info=True)
            self.timer_after_id = None

    def cancel_break_job(self) -> None:
        if self.break_after_id:
            try:
                self.after_cancel(self.break_after_id)
            except Exception:
                logger.debug("Could not cancel break job", exc_info=True)
            self.break_after_id = None

    def destroy_break_overlay(self) -> None:
        if self.break_overlay is not None:
            try:
                if self.break_overlay.winfo_exists():
                    self.break_overlay.destroy()
            except Exception:
                logger.debug("Could not destroy break overlay", exc_info=True)
        self.break_overlay = None
        self.break_counter_label = None
        self.ani_btn = None

    def schedule_timer_tick(self) -> None:
        self.cancel_timer_job()
        self.timer_after_id = self.after(TIMER_TICK_MS, self.run_timer_logic)

    def schedule_break_tick(self) -> None:
        self.cancel_break_job()
        self.break_after_id = self.after(TIMER_TICK_MS, self.run_break_logic)

    def start_monitoring(self) -> None:
        self.session_state.is_monitoring = True
        self.start_focus_session()

    def stop_monitoring(self) -> None:
        self.session_state.is_monitoring = False
        self.session_state.is_on_break = False
        self.session_state.session_deadline = None
        self.session_state.break_deadline = None
        self.cancel_timer_job()
        self.cancel_break_job()
        self.destroy_break_overlay()
        self.refresh_dashboard()

    def toggle_monitoring(self) -> None:
        if self.session_state.is_monitoring:
            self.stop_monitoring()
        else:
            self.start_monitoring()

    def start_focus_session(self) -> None:
        self.cancel_timer_job()
        self.cancel_break_job()
        self.destroy_break_overlay()
        self.session_state.is_monitoring = True
        self.session_state.is_on_break = False
        self.session_state.session_deadline = time.monotonic() + (self.session_state.interval_mins * 60)
        self.refresh_dashboard()
        self.schedule_timer_tick()

    def run_timer_logic(self) -> None:
        self.timer_after_id = None
        if not self.session_state.is_monitoring or self.session_state.is_on_break or self.session_state.session_deadline is None:
            return
        self.update_timer_value()
        if self.get_focus_remaining() <= 0:
            self.open_break_overlay()
            return
        self.schedule_timer_tick()

    def open_break_overlay(self) -> None:
        self.cancel_timer_job()
        self.session_state.is_on_break = True
        self.session_state.break_deadline = time.monotonic() + self.session_state.break_seconds
        self.destroy_break_overlay()

        overlay = ctk.CTkToplevel(self)
        overlay.attributes("-fullscreen", True, "-topmost", True)
        overlay.configure(fg_color=("#E6F3FF", "#06101D"))
        overlay.focus_force()
        overlay.grab_set()
        overlay.protocol("WM_DELETE_WINDOW", lambda: None)
        self.break_overlay = overlay

        panel = ctk.CTkFrame(
            overlay,
            corner_radius=34,
            fg_color=CARD_BG,
            border_width=1,
            border_color=BORDER,
            width=700,
            height=620,
        )
        panel.place(relx=0.5, rely=0.5, anchor="center")
        panel.pack_propagate(False)

        ctk.CTkLabel(
            panel,
            text=self.rtl(self.copy("break_title")),
            font=self.ui_font(26, "bold", "display"),
            text_color=TEXT,
        ).pack(pady=(34, 8))

        ctk.CTkLabel(
            panel,
            text=self.rtl(self.copy("break_hint")),
            font=self.ui_font(14),
            text_color=MUTED,
            wraplength=520,
            justify="center",
        ).pack(pady=(0, 20))

        messages = BREAK_MESSAGES.get(self.session_state.language, BREAK_MESSAGES[DEFAULT_LANGUAGE])
        ctk.CTkLabel(
            panel,
            text=self.rtl(random.choice(messages)),
            font=self.ui_font(28, "bold", "display"),
            text_color=TEXT,
            wraplength=560,
            justify="center",
        ).pack(pady=(0, 24))

        try:
            companion_image = self.get_companion_image(size=(220, 220))
            if companion_image is None:
                raise ValueError("Companion image could not be loaded")
            self.ani_btn = ctk.CTkButton(
                panel,
                image=companion_image,
                text=self.rtl(self.copy("tap_play")),
                compound="top",
                font=self.ui_font(18, "bold"),
                fg_color="transparent",
                text_color=TEXT,
                hover_color=("#EAF4FF", "#19263B"),
                command=self.move_ani,
            )
            self.ani_btn.image = companion_image
            self.ani_btn.pack(pady=(0, 20))
        except Exception:
            logger.warning("Could not display companion in break overlay", exc_info=True)
            self.ani_btn = None

        self.break_counter_label = ctk.CTkLabel(
            panel,
            text=self.format_clock(self.session_state.break_seconds),
            font=self.ui_font(56, "bold", "display"),
            text_color=ACCENT,
        )
        self.break_counter_label.pack(pady=(0, 24))

        ctk.CTkButton(
            panel,
            text=self.rtl(self.copy("skip")),
            fg_color=DANGER,
            hover_color=DANGER_HOVER,
            text_color=BUTTON_TEXT,
            corner_radius=26,
            height=54,
            width=240,
            font=self.ui_font(17, "bold"),
            command=lambda: self.finish_break("skip"),
        ).pack(pady=(0, 20))

        self.refresh_dashboard()
        self.schedule_break_tick()

    def run_break_logic(self) -> None:
        self.break_after_id = None
        if not self.session_state.is_monitoring or not self.session_state.is_on_break or not self.widget_is_alive(self.break_overlay):
            return

        remaining = self.get_break_remaining()
        if self.break_counter_label is not None:
            self.break_counter_label.configure(text=self.format_clock(remaining))
        self.update_timer_value()

        if remaining <= 0:
            self.finish_break("complete")
            return

        self.schedule_break_tick()

    def finish_break(self, action: str) -> None:
        if action in {"complete", "skip"}:
            self.stats_store.log(action)

        self.cancel_break_job()
        self.destroy_break_overlay()
        self.session_state.break_deadline = None
        self.session_state.is_on_break = False
        self.refresh_stats()

        if self.session_state.is_monitoring:
            self.start_focus_session()
        else:
            self.refresh_dashboard()

    def move_ani(self) -> None:
        if not self.ani_btn:
            return
        self.ani_btn.place_forget()
        self.ani_btn.place(
            relx=random.uniform(0.24, 0.76),
            rely=random.uniform(0.34, 0.64),
            anchor="center",
        )

    def update_interval_minutes(self, value: float) -> None:
        self.session_state.interval_mins = int(value)
        self.persist_settings()
        if self.session_state.is_monitoring and not self.session_state.is_on_break:
            self.start_focus_session()
        else:
            self.refresh_dashboard()

    def update_break_seconds(self, value: float) -> None:
        self.session_state.break_seconds = int(value)
        self.persist_settings()
        if self.session_state.is_on_break:
            self.session_state.break_deadline = time.monotonic() + self.session_state.break_seconds
        self.refresh_dashboard()

    def change_companion(self, choice: str) -> None:
        self.session_state.selected_companion = choice
        self.persist_settings()
        self.refresh_dashboard()

    def change_theme_live(self, label: str) -> None:
        self.session_state.theme = self.theme_value_from_label(label)
        self.persist_settings()
        ctk.set_appearance_mode(self.session_state.theme.lower())
        self.setup_ui(selected_tab_key="tab_settings")
        self.after(0, self.set_app_icon)

    def change_lang_live(self, language: str) -> None:
        if language not in SUPPORTED_LANGUAGES:
            return
        self.session_state.language = language
        self.persist_settings()
        self.setup_ui(selected_tab_key="tab_settings")

    def update_button_style(self) -> None:
        if not self.attr_widget_is_alive("btn_main"):
            return
        is_active = self.session_state.is_monitoring
        text = self.copy("stop") if is_active else self.copy("start")
        fg_color = DANGER if is_active else ACCENT
        hover_color = DANGER_HOVER if is_active else ACCENT_HOVER
        self.btn_main.configure(
            text=self.rtl(text),
            fg_color=fg_color,
            hover_color=hover_color,
            text_color=BUTTON_TEXT,
        )

    def translate_theme_value(self, value: str) -> str:
        theme_map = {
            "System": self.copy("theme_system"),
            "Dark": self.copy("theme_dark"),
            "Light": self.copy("theme_light"),
        }
        return theme_map[value]

    def theme_value_from_label(self, label: str) -> str:
        label_map = {
            self.copy("theme_system"): "System",
            self.copy("theme_dark"): "Dark",
            self.copy("theme_light"): "Light",
        }
        return label_map.get(label, "System")

    def on_slider_change(self, value: float, unit: str, label, command) -> None:
        command(value)
        label.configure(text=self.format_value_with_unit(value, unit))

    def toggle_startup_registry(self) -> None:
        StartupManager.set_enabled(
            enabled=bool(self.startup_switch.get()),
            launch_command=StartupManager.launch_command(self.paths.base_dir / "SaveMyEye.py"),
        )

    def create_stat_card(self, parent, title: str, value: int, accent_color: str):
        justify, anchor = self.align()
        card = ctk.CTkFrame(parent, fg_color=CARD_BG, corner_radius=24, border_width=1, border_color=BORDER)
        card.pack(side="left", expand=True, fill="x", padx=6)

        stripe = ctk.CTkFrame(card, fg_color=accent_color, height=4, corner_radius=999)
        stripe.pack(fill="x", padx=14, pady=(14, 10))

        ctk.CTkLabel(
            card,
            text=self.rtl(title),
            font=self.ui_font(12, "bold"),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=16)

        value_label = ctk.CTkLabel(
            card,
            text=str(value),
            font=self.ui_font(28, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        )
        value_label.pack(fill="x", padx=16, pady=(2, 16))
        return value_label

    def create_summary_chip(self, parent, title: str, value: str, accent_color: str):
        justify, anchor = self.align()
        chip = ctk.CTkFrame(parent, fg_color=CARD_MUTED, corner_radius=20, border_width=1, border_color=BORDER)
        chip.pack(side="left", expand=True, fill="x", padx=4)

        dot = ctk.CTkFrame(chip, fg_color=accent_color, width=10, height=10, corner_radius=999)
        dot.pack(anchor=anchor, padx=14, pady=(14, 6))

        ctk.CTkLabel(
            chip,
            text=self.rtl(title),
            font=self.ui_font(11, "bold"),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=14)

        value_label = ctk.CTkLabel(
            chip,
            text=self.rtl(value),
            font=self.ui_font(16, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        )
        value_label.pack(fill="x", padx=14, pady=(2, 14))
        return value_label

    def create_slider_setting(self, parent, title: str, value: int, from_: int, to: int, unit: str, accent_color: str, command):
        justify, anchor = self.align()
        block = ctk.CTkFrame(parent, fg_color=CARD_MUTED, corner_radius=22, border_width=1, border_color=BORDER)
        block.pack(fill="x", padx=20, pady=(0, 12))

        head = ctk.CTkFrame(block, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(16, 10))

        ctk.CTkLabel(
            head,
            text=self.rtl(title),
            font=self.ui_font(13, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(side="left" if not self.is_rtl() else "right")

        value_label = ctk.CTkLabel(
            head,
            text=self.format_value_with_unit(value, unit),
            font=self.ui_font(14, "bold"),
            text_color=accent_color,
        )
        value_label.pack(side="right" if not self.is_rtl() else "left")

        slider = ctk.CTkSlider(
            block,
            from_=from_,
            to=to,
            button_color=accent_color,
            progress_color=accent_color,
            button_hover_color=accent_color,
            command=lambda current_value: self.on_slider_change(current_value, unit, value_label, command),
        )
        slider.set(value)
        slider.pack(fill="x", padx=16, pady=(0, 16))
        return slider

    def create_option_setting(self, parent, title: str, values: list[str], current_value: str, command):
        justify, anchor = self.align()
        block = ctk.CTkFrame(parent, fg_color=CARD_MUTED, corner_radius=22, border_width=1, border_color=BORDER)
        block.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(
            block,
            text=self.rtl(title),
            font=self.ui_font(13, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=16, pady=(16, 8))

        menu = ctk.CTkOptionMenu(
            block,
            values=values,
            command=command,
            corner_radius=16,
            fg_color=ACCENT,
            button_color=ACCENT,
            button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=CARD_BG,
            dropdown_hover_color=CARD_SOFT,
            font=self.ui_font(13),
            dropdown_font=self.ui_font(13),
            anchor=anchor,
            text_color=BUTTON_TEXT,
        )
        menu.set(current_value)
        menu.pack(fill="x", padx=16, pady=(0, 16))
        return menu

    def create_switch_setting(self, parent, title: str):
        block = ctk.CTkFrame(parent, fg_color=CARD_MUTED, corner_radius=22, border_width=1, border_color=BORDER)
        block.pack(fill="x", padx=20, pady=(0, 12))

        switch = ctk.CTkSwitch(
            block,
            text=self.rtl(title),
            font=self.ui_font(13, "bold"),
            text_color=TEXT,
            button_color=ACCENT,
            progress_color=SUCCESS,
            command=self.toggle_startup_registry,
        )
        switch.pack(fill="x", padx=16, pady=16)
        if StartupManager.is_enabled():
            switch.select()
        return switch

    def select_companion_for_edit(self, name: str | None = None) -> None:
        name = name or self.session_state.selected_companion
        companion = next((item for item in self.companions if item.name == name), None)
        if companion is None:
            return

        self.session_state.selected_companion = companion.name
        self.persist_settings()
        self.editing_companion_id = companion.id
        self.form_image_path = None

        if self.attr_widget_is_alive("companion_name_entry"):
            self.companion_name_entry.delete(0, "end")
            self.companion_name_entry.insert(0, companion.name)

        if self.attr_widget_is_alive("companion_image_label"):
            self.companion_image_label.configure(text=Path(companion.light_image_path).name)

        if self.attr_widget_is_alive("companion_preview_label"):
            preview = self.get_companion_image(companion, size=(150, 150))
            self.companion_preview_image = preview
            self.companion_preview_label.configure(image=preview, text="" if preview else companion.name)

        if self.attr_widget_is_alive("companion_status_label"):
            badge = self.copy("builtin_companion") if companion.is_builtin else self.copy("custom_companion")
            self.companion_status_label.configure(text=self.rtl(f"{self.copy('selected_companion')} | {badge}"))

        self.refresh_dashboard()

    def start_new_companion(self) -> None:
        self.editing_companion_id = None
        self.form_image_path = None
        self.companion_name_entry.delete(0, "end")
        self.companion_image_label.configure(text=self.rtl(self.copy("no_image")))
        self.companion_preview_label.configure(image=None, text="+")
        self.companion_status_label.configure(text=self.rtl(self.copy("custom_companion")))

    def choose_companion_image(self) -> None:
        path = filedialog.askopenfilename(
            title=self.copy("choose_image"),
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.webp *.gif *.bmp"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return

        self.form_image_path = path
        self.companion_image_label.configure(text=Path(path).name)
        try:
            preview = self.images.single(path, (150, 150))
            self.companion_preview_image = preview
            self.companion_preview_label.configure(image=preview, text="")
        except Exception:
            logger.warning("Failed to preview companion image %s", path, exc_info=True)
            messagebox.showerror(WINDOW_TITLE, "This image could not be opened.")

    def save_companion(self) -> None:
        name = self.companion_name_entry.get().strip()
        editing_companion = self.get_editing_companion()

        if not name:
            messagebox.showwarning(WINDOW_TITLE, self.copy("name_required"))
            return

        if editing_companion is None and not self.form_image_path:
            messagebox.showwarning(WINDOW_TITLE, self.copy("image_required"))
            return

        if editing_companion is not None and editing_companion.is_builtin and not self.form_image_path:
            messagebox.showwarning(WINDOW_TITLE, self.copy("image_required"))
            return

        try:
            if editing_companion is None:
                saved_companion = self.companion_repository.create_companion(name, self.form_image_path)
            elif editing_companion.is_builtin:
                saved_companion = self.companion_repository.create_companion(name, self.form_image_path)
            else:
                saved_companion = self.companion_repository.update_companion(editing_companion, name, self.form_image_path)
        except sqlite3.IntegrityError:
            messagebox.showwarning(WINDOW_TITLE, "A companion with that name already exists.")
            return

        self.refresh_companions()
        self.session_state.selected_companion = saved_companion.name
        self.persist_settings()
        self.setup_ui(selected_tab_key="tab_companions")
        self.select_companion_for_edit(saved_companion.name)

    def delete_companion(self) -> None:
        companion = self.get_editing_companion()
        if companion is None:
            return
        if len(self.companions) <= 1:
            messagebox.showwarning(WINDOW_TITLE, self.copy("cannot_delete_last"))
            return
        if companion.is_builtin:
            messagebox.showwarning(WINDOW_TITLE, self.copy("cannot_delete_builtin"))
            return

        self.companion_repository.delete_companion(companion)
        self.refresh_companions()
        self.session_state.selected_companion = self.companions[0].name
        self.persist_settings()
        self.setup_ui(selected_tab_key="tab_companions")
        self.select_companion_for_edit(self.session_state.selected_companion)

    def build_dashboard_tab(self, tab) -> None:
        justify, anchor = self.align()
        completed, skipped = self.stats_store.report_last_24h()

        tab.grid_columnconfigure(0, weight=1, uniform="dash")
        tab.grid_columnconfigure(1, weight=1, uniform="dash")
        tab.grid_rowconfigure(0, weight=1)

        hero = ctk.CTkFrame(tab, fg_color=CARD_SOFT, corner_radius=22, border_width=1, border_color=BORDER)
        hero.grid(row=0, column=0, sticky="nsew", padx=(8, 6), pady=8)

        hero_top = ctk.CTkFrame(hero, fg_color="transparent")
        hero_top.pack(fill="x", padx=20, pady=(20, 12))

        hero_text = ctk.CTkFrame(hero_top, fg_color="transparent")
        hero_text.pack(side="right" if self.is_rtl() else "left", fill="both", expand=True)

        self.hero_badge = ctk.CTkLabel(
            hero_text,
            text="",
            fg_color=("#D9F0FF", "#17314C"),
            text_color=ACCENT,
            corner_radius=999,
            padx=12,
            pady=6,
            font=self.ui_font(11, "bold"),
        )
        self.hero_badge.pack(anchor=anchor, pady=(0, 10))

        self.title_label = ctk.CTkLabel(
            hero_text,
            text=self.rtl(self.copy("app_title")),
            font=self.ui_font(18, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        )
        self.title_label.pack(fill="x")

        self.hero_title_label = ctk.CTkLabel(
            hero_text,
            text=self.rtl(self.copy("hero_title")),
            font=self.ui_font(25, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
            wraplength=420,
        )
        self.hero_title_label.pack(fill="x", pady=(4, 8))

        self.hero_subtitle_label = ctk.CTkLabel(
            hero_text,
            text=self.rtl(self.copy("hero_subtitle")),
            font=self.ui_font(13),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
            wraplength=420,
        )
        self.hero_subtitle_label.pack(fill="x", pady=(0, 8))

        if self.logo_image:
            ctk.CTkLabel(hero_top, image=self.logo_image, text="").pack(side="left" if self.is_rtl() else "right", padx=(14, 0))

        stats_row = ctk.CTkFrame(hero, fg_color="transparent")
        stats_row.pack(fill="x", padx=12, pady=(4, 12))
        self.dashboard_done_value_label = self.create_stat_card(stats_row, self.copy("done"), completed, SUCCESS)
        self.dashboard_skip_value_label = self.create_stat_card(stats_row, self.copy("skipped"), skipped, WARNING)

        companion = self.get_selected_companion()
        companion_card = ctk.CTkFrame(hero, fg_color=CARD_BG, corner_radius=18, border_width=1, border_color=BORDER)
        companion_card.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        active_image = self.get_companion_image(companion, size=(118, 118))
        self.active_companion_image = active_image
        self.active_companion_image_label = ctk.CTkLabel(companion_card, image=active_image, text="" if active_image else companion.name)
        self.active_companion_image_label.pack(side="left", padx=20, pady=16)

        companion_text = ctk.CTkFrame(companion_card, fg_color="transparent")
        companion_text.pack(side="left", fill="both", expand=True, padx=(0, 18), pady=16)
        ctk.CTkLabel(
            companion_text,
            text=self.rtl(self.copy("friend_chip")),
            font=self.ui_font(12, "bold"),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x")
        self.active_companion_name_label = ctk.CTkLabel(
            companion_text,
            text=self.rtl(companion.name),
            font=self.ui_font(24, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        )
        self.active_companion_name_label.pack(fill="x", pady=(4, 0))

        timer_card = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        timer_card.grid(row=0, column=1, sticky="nsew", padx=(6, 8), pady=8)

        self.timer_heading_label = ctk.CTkLabel(
            timer_card,
            text=self.rtl(self.copy("timer_title")),
            font=self.ui_font(16, "bold"),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        )
        self.timer_heading_label.pack(fill="x", padx=26, pady=(26, 8))

        self.status_pill = ctk.CTkLabel(timer_card, text="", font=self.ui_font(11, "bold"), corner_radius=999, padx=12, pady=6)
        self.status_pill.pack(anchor=anchor, padx=26)

        self.timer_value_label = ctk.CTkLabel(timer_card, text="20:00", font=self.ui_font(78, "bold", "display"), text_color=TEXT)
        self.timer_value_label.pack(pady=(34, 8))

        self.timer_hint_label = ctk.CTkLabel(
            timer_card,
            text=self.rtl(self.copy("timer_hint")),
            font=self.ui_font(13),
            text_color=MUTED,
            wraplength=410,
            justify="center",
        )
        self.timer_hint_label.pack(pady=(0, 18))

        chip_row = ctk.CTkFrame(timer_card, fg_color="transparent")
        chip_row.pack(fill="x", padx=18, pady=(0, 18))
        self.summary_focus_value = self.create_summary_chip(chip_row, self.copy("focus_chip"), f"{self.session_state.interval_mins} {self.copy('minutes')}", ACCENT)
        self.summary_break_value = self.create_summary_chip(chip_row, self.copy("break_chip"), f"{self.session_state.break_seconds} {self.copy('seconds')}", SUCCESS)
        self.summary_friend_value = self.create_summary_chip(chip_row, self.copy("friend_chip"), self.session_state.selected_companion, WARNING)

        self.btn_main = ctk.CTkButton(
            timer_card,
            text=self.rtl(self.copy("start")),
            height=58,
            corner_radius=20,
            font=self.ui_font(17, "bold"),
            command=self.toggle_monitoring,
        )
        self.btn_main.pack(fill="x", padx=26, pady=(4, 26))

    def build_companions_tab(self, tab) -> None:
        justify, anchor = self.align()
        names = [companion.name for companion in self.companions]

        tab.grid_columnconfigure(0, weight=1, uniform="companions")
        tab.grid_columnconfigure(1, weight=1, uniform="companions")
        tab.grid_rowconfigure(0, weight=1)

        library = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        library.grid(row=0, column=0, sticky="nsew", padx=(8, 6), pady=8)

        ctk.CTkLabel(
            library,
            text=self.rtl(self.copy("companion_library")),
            font=self.ui_font(22, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(22, 4))
        ctk.CTkLabel(
            library,
            text=self.rtl(self.copy("companion_hint")),
            font=self.ui_font(12),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
            wraplength=430,
        ).pack(fill="x", padx=22, pady=(0, 18))

        self.companion_select_menu = ctk.CTkOptionMenu(
            library,
            values=names,
            command=self.select_companion_for_edit,
            corner_radius=16,
            fg_color=ACCENT,
            button_color=ACCENT,
            button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=CARD_BG,
            dropdown_hover_color=CARD_SOFT,
            font=self.ui_font(13),
            dropdown_font=self.ui_font(13),
            text_color=BUTTON_TEXT,
            anchor=anchor,
        )
        self.companion_select_menu.set(self.session_state.selected_companion)
        self.companion_select_menu.pack(fill="x", padx=22, pady=(0, 14))

        preview_card = ctk.CTkFrame(library, fg_color=CARD_MUTED, corner_radius=18, border_width=1, border_color=BORDER)
        preview_card.pack(fill="both", expand=True, padx=22, pady=(0, 22))
        self.companion_preview_label = ctk.CTkLabel(
            preview_card,
            text="+",
            font=self.ui_font(48, "bold", "display"),
            text_color=ACCENT,
        )
        self.companion_preview_label.pack(pady=(34, 12))
        self.companion_status_label = ctk.CTkLabel(preview_card, text="", font=self.ui_font(13, "bold"), text_color=MUTED)
        self.companion_status_label.pack(pady=(0, 24))

        form = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        form.grid(row=0, column=1, sticky="nsew", padx=(6, 8), pady=8)

        ctk.CTkLabel(
            form,
            text=self.rtl(self.copy("edit_companion")),
            font=self.ui_font(22, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(22, 18))

        ctk.CTkLabel(
            form,
            text=self.rtl(self.copy("companion_name")),
            font=self.ui_font(13, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(0, 8))
        self.companion_name_entry = ctk.CTkEntry(form, height=42, corner_radius=14, font=self.ui_font(14))
        self.companion_name_entry.pack(fill="x", padx=22, pady=(0, 16))

        ctk.CTkLabel(
            form,
            text=self.rtl(self.copy("companion_image")),
            font=self.ui_font(13, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(0, 8))
        image_row = ctk.CTkFrame(form, fg_color="transparent")
        image_row.pack(fill="x", padx=22, pady=(0, 18))
        self.companion_image_label = ctk.CTkLabel(
            image_row,
            text=self.rtl(self.copy("no_image")),
            font=self.ui_font(12),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        )
        self.companion_image_label.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            image_row,
            text=self.rtl(self.copy("choose_image")),
            width=140,
            height=40,
            corner_radius=14,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            font=self.ui_font(13, "bold"),
            command=self.choose_companion_image,
        ).pack(side="right")

        action_row = ctk.CTkFrame(form, fg_color="transparent")
        action_row.pack(fill="x", padx=22, pady=(16, 10))
        ctk.CTkButton(
            action_row,
            text=self.rtl(self.copy("save_companion")),
            height=46,
            corner_radius=16,
            fg_color=SUCCESS,
            hover_color="#16A34A",
            font=self.ui_font(14, "bold"),
            command=self.save_companion,
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(
            action_row,
            text=self.rtl(self.copy("new_companion")),
            height=46,
            corner_radius=16,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            font=self.ui_font(14, "bold"),
            command=self.start_new_companion,
        ).pack(side="left", fill="x", expand=True, padx=6)
        ctk.CTkButton(
            action_row,
            text=self.rtl(self.copy("delete_companion")),
            height=46,
            corner_radius=16,
            fg_color=DANGER,
            hover_color=DANGER_HOVER,
            font=self.ui_font(14, "bold"),
            command=self.delete_companion,
        ).pack(side="left", fill="x", expand=True, padx=(6, 0))

        self.select_companion_for_edit(self.session_state.selected_companion)

    def build_settings_tab(self, tab) -> None:
        justify, anchor = self.align()

        tab.grid_columnconfigure(0, weight=1, uniform="settings")
        tab.grid_columnconfigure(1, weight=1, uniform="settings")
        tab.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 6), pady=8)
        right = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 8), pady=8)

        for parent, title, hint in ((left, self.copy("settings"), self.copy("settings_hint")), (right, self.copy("choose_animal"), self.copy("friend_chip"))):
            ctk.CTkLabel(
                parent,
                text=self.rtl(title),
                font=self.ui_font(20, "bold", "display"),
                text_color=TEXT,
                anchor=anchor,
                justify=justify,
            ).pack(fill="x", padx=20, pady=(18, 4))
            ctk.CTkLabel(
                parent,
                text=self.rtl(hint),
                font=self.ui_font(12),
                text_color=MUTED,
                anchor=anchor,
                justify=justify,
            ).pack(fill="x", padx=20, pady=(0, 14))

        self.create_slider_setting(left, self.copy("interval"), self.session_state.interval_mins, 1, 60, self.copy("minutes"), ACCENT, self.update_interval_minutes)
        self.create_slider_setting(left, self.copy("break_dur"), self.session_state.break_seconds, 10, 120, self.copy("seconds"), SUCCESS, self.update_break_seconds)
        self.startup_switch = self.create_switch_setting(left, self.copy("startup"))

        self.settings_companion_menu = self.create_option_setting(right, self.copy("choose_animal"), [companion.name for companion in self.companions], self.session_state.selected_companion, self.change_companion)
        self.create_option_setting(
            right,
            self.copy("theme"),
            [self.copy("theme_system"), self.copy("theme_dark"), self.copy("theme_light")],
            self.translate_theme_value(self.session_state.theme),
            self.change_theme_live,
        )
        self.create_option_setting(right, self.copy("lang"), list(SUPPORTED_LANGUAGES), self.session_state.language, self.change_lang_live)

    def build_stats_tab(self, tab) -> None:
        justify, anchor = self.align()
        completed, skipped = self.stats_store.report_last_24h()

        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(tab, fg_color=CARD_SOFT, corner_radius=22, border_width=1, border_color=BORDER)
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 6))
        ctk.CTkLabel(
            header,
            text=self.rtl(self.copy("stats_title")),
            font=self.ui_font(22, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(18, 4))
        ctk.CTkLabel(
            header,
            text=self.rtl(self.copy("stats_hint")),
            font=self.ui_font(13),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(0, 18))

        body = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        body.grid(row=1, column=0, sticky="nsew", padx=8, pady=(6, 8))

        stats_row = ctk.CTkFrame(body, fg_color="transparent")
        stats_row.pack(fill="x", padx=16, pady=(22, 18))
        self.stats_done_value_label = self.create_stat_card(stats_row, self.copy("done"), completed, SUCCESS)
        self.stats_skip_value_label = self.create_stat_card(stats_row, self.copy("skipped"), skipped, WARNING)

        info = ctk.CTkFrame(body, fg_color=CARD_MUTED, corner_radius=18, border_width=1, border_color=BORDER)
        info.pack(fill="x", padx=22, pady=(0, 22))
        ctk.CTkLabel(
            info,
            text=self.rtl(f"{len(self.companions)} companions | SQLite: {self.paths.db_file.name}"),
            font=self.ui_font(14, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=18, pady=(18, 6))
        contact = ctk.CTkLabel(
            info,
            text=self.rtl(self.copy("contact")),
            font=self.ui_font(12, "underline"),
            text_color=MUTED,
            cursor="hand2",
            anchor=anchor,
            justify=justify,
        )
        contact.pack(fill="x", padx=18, pady=(0, 18))
        contact.bind("<Button-1>", lambda _event: webbrowser.open(f"mailto:{CONTACT_EMAIL}"))

    def setup_ui(self, selected_tab_key: str = "tab_dashboard") -> None:
        self.rebuilding_ui = True
        for widget in self.winfo_children():
            widget.destroy()

        shell = ctk.CTkFrame(self, fg_color="transparent")
        shell.pack(fill="both", expand=True, padx=14, pady=14)

        self.tabs = ctk.CTkTabview(
            shell,
            fg_color="transparent",
            segmented_button_selected_color=ACCENT,
            segmented_button_selected_hover_color=ACCENT_HOVER,
            segmented_button_unselected_color=CARD_BG,
            segmented_button_unselected_hover_color=CARD_SOFT,
            text_color=BUTTON_TEXT,
            corner_radius=18,
        )
        self.tabs.pack(fill="both", expand=True)

        dashboard_tab = self.tabs.add(self.copy("tab_dashboard"))
        companions_tab = self.tabs.add(self.copy("tab_companions"))
        settings_tab = self.tabs.add(self.copy("tab_settings"))
        stats_tab = self.tabs.add(self.copy("tab_stats"))

        self.build_dashboard_tab(dashboard_tab)
        self.build_companions_tab(companions_tab)
        self.build_settings_tab(settings_tab)
        self.build_stats_tab(stats_tab)

        self.tabs.set(self.copy(selected_tab_key, self.copy("tab_dashboard")))

        self.rebuilding_ui = False
        self.refresh_dashboard()


def run() -> None:
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    configure_process()
    try:
        app = SaveMyEyeApp()
        app.mainloop()
    except Exception:
        logger.critical("Unhandled error in SaveMyEye", exc_info=True)
        raise

