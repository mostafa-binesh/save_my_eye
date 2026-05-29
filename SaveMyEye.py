import customtkinter as ctk
import json
import math
import os
import random
import shutil
import sqlite3
import sys
import time
import webbrowser
import winreg
import ctypes
import tkinter.font as tkfont
import uuid
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

MY_APP_ID = u"miralai.savemyeye.v3"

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


try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(MY_APP_ID)
except Exception:
    pass

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(APP_DIR)

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def make_ctk_image(light_path, dark_path, size):
    light_image = Image.open(resource_path(light_path)).resize(size, Image.Resampling.LANCZOS)
    dark_image = Image.open(resource_path(dark_path)).resize(size, Image.Resampling.LANCZOS)
    return ctk.CTkImage(light_image=light_image, dark_image=dark_image, size=size)


def image_source_path(path):
    if os.path.isabs(path):
        return path
    return resource_path(path)


def make_single_ctk_image(path, size):
    image = Image.open(image_source_path(path)).resize(size, Image.Resampling.LANCZOS)
    return ctk.CTkImage(light_image=image, dark_image=image, size=size)


class SaveMyEye(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.stats_file = "stats.json"
        self.db_file = os.path.join(APP_DIR, "savemyeye.sqlite3")
        self.companion_image_dir = os.path.join(APP_DIR, "companion_images")
        self.stats_data = self.load_stats()

        self.current_lang = "English"
        self.current_theme = "System"
        self.interval_mins = 20
        self.break_seconds = 20
        self.selected_animal = "Dino"

        self.is_monitoring = False
        self.is_on_break = False
        self.session_deadline = None
        self.break_deadline = None
        self.timer_after_id = None
        self.break_after_id = None
        self.break_overlay = None
        self.break_counter_label = None
        self.font_cache = {}

        self.animals = {
            "Dino": {"light": "dino_light.png", "dark": "dino_dark.png"},
            "Sheep": {"light": "sheep_light.webp", "dark": "sheep_dark.jpg"},
            "Batman": {"light": "batman_light.webp", "dark": "batman_dark.webp"},
            "Duck": {"light": "duck_light.webp", "dark": "duck_dark.webp"},
        }
        self.init_database()
        self.companions = self.load_companions()

        self.break_messages = {
            "English": [
                "Breathe deeply and reset your focus",
                "Look 20 feet away and soften your eyes",
                "Roll your shoulders and relax your jaw",
                "Blink slowly and rest your vision",
                "Hydrate and let your mind settle",
                "Stand up and stretch your neck",
                "Pause for a moment of calm",
            ],
            "Persian": [
                "یک نفس عمیق بکش و ذهنت را تازه کن",
                "به دوردست نگاه کن و چشمانت را آرام کن",
                "شانه‌هایت را رها کن و فکت را شل کن",
                "چند بار آرام پلک بزن و استراحت کن",
                "کمی آب بنوش و ذهنت را سبک کن",
                "بلند شو و گردنت را آرام بکش",
                "چند لحظه مکث کن و نفست را تنظیم کن",
            ],
        }

        self.all_translations = {
            "English": {
                "app_title": "Save My Eye",
                "hero_title": "A softer rhythm for long screen days",
                "hero_subtitle": "Protect your focus with calm intervals, gentle breaks, and a cleaner daily flow.",
                "status_idle": "Ready when you are",
                "status_focus": "Focus session running",
                "status_break": "Break in progress",
                "badge_idle": "Idle",
                "badge_focus": "Protecting",
                "badge_break": "Breathing",
                "timer_title": "Next reset",
                "timer_hint": "Stay with your work until the next guided eye break.",
                "done": "Completed",
                "skipped": "Skipped",
                "focus_chip": "Focus",
                "break_chip": "Break",
                "friend_chip": "Companion",
                "settings": "Settings",
                "settings_hint": "Tune the rhythm, visuals, and language below.",
                "tab_dashboard": "Dashboard",
                "tab_companions": "Companions",
                "tab_settings": "Settings",
                "tab_stats": "Stats",
                "companion_library": "Companion library",
                "companion_hint": "Create, edit, and delete the companion that appears during breaks.",
                "companion_name": "Name",
                "companion_image": "Image",
                "choose_image": "Choose image",
                "save_companion": "Save companion",
                "new_companion": "New companion",
                "delete_companion": "Delete",
                "edit_companion": "Edit",
                "builtin_companion": "Built in",
                "custom_companion": "Custom",
                "selected_companion": "Selected",
                "stats_title": "Last 24 hours",
                "stats_hint": "A quick read on completed and skipped breaks.",
                "no_image": "No image selected",
                "name_required": "Please enter a companion name.",
                "image_required": "Please choose an image for a custom companion.",
                "cannot_delete_last": "Keep at least one companion.",
                "cannot_delete_builtin": "Built-in companions can be edited by creating a custom version.",
                "interval": "Focus length",
                "break_dur": "Break length",
                "theme": "Theme",
                "lang": "Language",
                "choose_animal": "Companion",
                "startup": "Launch on startup",
                "start": "Start protecting my eyes",
                "stop": "Stop session",
                "skip": "Skip break",
                "tap_play": "Catch me",
                "contact": "Contact",
                "next": "Next",
                "minutes": "min",
                "seconds": "sec",
                "theme_system": "System",
                "theme_dark": "Dark",
                "theme_light": "Light",
                "break_title": "Time to look away",
                "break_hint": "Let your eyes relax before the next round.",
            },
            "Persian": {
                "app_title": "Save My Eye",
                "hero_title": "یک ریتم آرام‌تر برای روزهای طولانی پشت صفحه",
                "hero_subtitle": "با فاصله‌های هوشمند و استراحت‌های کوتاه، تمرکزت را نگه دار و از چشمت مراقبت کن.",
                "status_idle": "هر وقت آماده بودی شروع می‌کنیم",
                "status_focus": "چرخه مراقبت فعال است",
                "status_break": "الان وقت استراحت است",
                "badge_idle": "آماده",
                "badge_focus": "مراقبت",
                "badge_break": "آرامش",
                "timer_title": "تا استراحت بعدی",
                "timer_hint": "تا رسیدن زمان استراحت، با خیال راحت روی کارت بمان.",
                "done": "انجام شده",
                "skipped": "رد شده",
                "focus_chip": "تمرکز",
                "break_chip": "استراحت",
                "friend_chip": "همراه",
                "settings": "تنظیمات",
                "settings_hint": "ریتم، ظاهر و زبان برنامه را اینجا تنظیم کن.",
                "tab_dashboard": "Dashboard",
                "tab_companions": "Companions",
                "tab_settings": "Settings",
                "tab_stats": "Stats",
                "companion_library": "Companion library",
                "companion_hint": "Create, edit, and delete the companion that appears during breaks.",
                "companion_name": "Name",
                "companion_image": "Image",
                "choose_image": "Choose image",
                "save_companion": "Save companion",
                "new_companion": "New companion",
                "delete_companion": "Delete",
                "edit_companion": "Edit",
                "builtin_companion": "Built in",
                "custom_companion": "Custom",
                "selected_companion": "Selected",
                "stats_title": "Last 24 hours",
                "stats_hint": "A quick read on completed and skipped breaks.",
                "no_image": "No image selected",
                "name_required": "Please enter a companion name.",
                "image_required": "Please choose an image for a custom companion.",
                "cannot_delete_last": "Keep at least one companion.",
                "cannot_delete_builtin": "Built-in companions can be edited by creating a custom version.",
                "interval": "زمان تمرکز",
                "break_dur": "زمان استراحت",
                "theme": "پوسته",
                "lang": "زبان",
                "choose_animal": "همراه",
                "startup": "اجرا هنگام روشن شدن سیستم",
                "start": "شروع مراقبت از چشم",
                "stop": "توقف چرخه",
                "skip": "رد کردن استراحت",
                "tap_play": "بگیرم اگر می‌تونی",
                "contact": "ارتباط با ما",
                "next": "بعدی",
                "minutes": "دقیقه",
                "seconds": "ثانیه",
                "theme_system": "سیستم",
                "theme_dark": "تیره",
                "theme_light": "روشن",
                "break_title": "وقت نگاه کردن به دوردست است",
                "break_hint": "قبل از شروع چرخه بعدی، به چشمت چند لحظه استراحت بده.",
            },
        }

        self.title("Save My Eye")
        self.geometry("1120x630")
        self.resizable(False, False)
        self.configure(fg_color=WINDOW_BG)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        try:
            self.logo_image = make_ctk_image("logo_light.png", "logo_dark.png", (90, 90))
        except Exception:
            self.logo_image = None

        ctk.set_appearance_mode("system")
        self.setup_ui()
        self.after(0, self.set_app_icon)

        if self.is_startup_enabled():
            self.after(700, self.start_monitoring)

    def set_app_icon(self):
        icon_ico_path = resource_path("icon.ico")
        icon_png_path = resource_path("icon.png")

        if sys.platform.startswith("win") and os.path.exists(icon_ico_path):
            try:
                self.iconbitmap(default=icon_ico_path)
                return
            except Exception as e:
                print(f"Error loading ICO: {e}")

        if os.path.exists(icon_png_path):
            try:
                img = Image.open(icon_png_path)
                self.tk_icon = ImageTk.PhotoImage(img)
                self.iconphoto(True, self.tk_icon)
            except Exception as e:
                print(f"Error loading PNG: {e}")

    def on_close(self):
        self.cancel_timer_job()
        self.cancel_break_job()
        self.destroy_break_overlay()
        self.destroy()

    def db_connect(self):
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        os.makedirs(self.companion_image_dir, exist_ok=True)
        with self.db_connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS companions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    light_image_path TEXT NOT NULL,
                    dark_image_path TEXT NOT NULL,
                    is_builtin INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            for name, paths in self.animals.items():
                conn.execute(
                    """
                    INSERT OR IGNORE INTO companions
                        (name, light_image_path, dark_image_path, is_builtin, created_at)
                    VALUES (?, ?, ?, 1, ?)
                    """,
                    (name, paths["light"], paths["dark"], datetime.now().isoformat()),
                )

    def load_companions(self):
        with self.db_connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, light_image_path, dark_image_path, is_builtin, created_at
                FROM companions
                ORDER BY is_builtin DESC, name COLLATE NOCASE
                """
            ).fetchall()

        companions = [dict(row) for row in rows]
        if companions and self.selected_animal not in {c["name"] for c in companions}:
            self.selected_animal = companions[0]["name"]
        return companions

    def get_selected_companion(self):
        if not getattr(self, "companions", None):
            self.companions = self.load_companions()
        return next((c for c in self.companions if c["name"] == self.selected_animal), self.companions[0])

    def get_companion_image(self, companion=None, size=(160, 160)):
        companion = companion or self.get_selected_companion()
        try:
            if companion["light_image_path"] == companion["dark_image_path"]:
                return make_single_ctk_image(companion["light_image_path"], size)
            return make_ctk_image(companion["light_image_path"], companion["dark_image_path"], size)
        except Exception:
            return None

    def copy_companion_image(self, source_path):
        os.makedirs(self.companion_image_dir, exist_ok=True)
        ext = os.path.splitext(source_path)[1].lower() or ".png"
        target = os.path.join(self.companion_image_dir, f"{uuid.uuid4().hex}{ext}")
        shutil.copy2(source_path, target)
        return target

    def refresh_companion_cache(self):
        self.companions = self.load_companions()
        self.animals = {
            c["name"]: {"light": c["light_image_path"], "dark": c["dark_image_path"]}
            for c in self.companions
        }

    def load_stats(self):
        if os.path.exists(self.stats_file):
            try:
                with open(self.stats_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def log_event(self, action):
        self.stats_data.append({"time": datetime.now().isoformat(), "action": action})
        with open(self.stats_file, "w", encoding="utf-8") as f:
            json.dump(self.stats_data, f, ensure_ascii=False)

    def get_24h_report(self):
        now = datetime.now()
        day_ago = now - timedelta(hours=24)
        recent = [e for e in self.stats_data if datetime.fromisoformat(e["time"]) > day_ago]
        done_count = sum(1 for e in recent if e["action"] == "complete")
        skipped_count = sum(1 for e in recent if e["action"] == "skip")
        return done_count, skipped_count

    def is_rtl(self):
        return self.current_lang == "Persian"

    def rtl_text(self, text):
        return f"\u202B{text}\u202C" if self.is_rtl() else text

    def text_align(self):
        return ("right", "e") if self.is_rtl() else ("left", "w")

    def current_copy(self):
        return self.all_translations[self.current_lang]

    def get_font_family(self, role="body"):
        cache_key = (self.current_lang, role)
        if cache_key in self.font_cache:
            return self.font_cache[cache_key]

        if self.is_rtl():
            choices = ["Vazirmatn", "IRANSans", "B Nazanin", "Tahoma", "Segoe UI"]
        elif role == "display":
            choices = ["Aptos Display", "SF Pro Display", "Segoe UI", "Arial"]
        else:
            choices = ["Aptos", "SF Pro Text", "Segoe UI", "Arial"]

        available = set(tkfont.families(self))
        family = next((name for name in choices if name in available), choices[-1])
        self.font_cache[cache_key] = family
        return family

    def ui_font(self, size, weight="normal", role="body"):
        return (self.get_font_family(role), size, weight)

    def is_startup_enabled(self):
        key = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            reg = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)
            reg_key = winreg.OpenKey(reg, key, 0, winreg.KEY_READ)
            winreg.QueryValueEx(reg_key, "SaveMyEyeApp")
            winreg.CloseKey(reg_key)
            return True
        except Exception:
            return False

    def toggle_startup_registry(self):
        enable = self.startup_switch.get()
        key = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            reg_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_ALL_ACCESS)
            if enable:
                if getattr(sys, "frozen", False):
                    launch_path = f'"{sys.executable}"'
                else:
                    pythonw_path = sys.executable.replace("python.exe", "pythonw.exe")
                    launch_path = f'"{pythonw_path}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(reg_key, "SaveMyEyeApp", 0, winreg.REG_SZ, launch_path)
            else:
                try:
                    winreg.DeleteValue(reg_key, "SaveMyEyeApp")
                except OSError:
                    pass
            winreg.CloseKey(reg_key)
        except Exception as e:
            print(e)

    def translate_theme_value(self, value):
        t = self.current_copy()
        theme_map = {
            "System": t["theme_system"],
            "Dark": t["theme_dark"],
            "Light": t["theme_light"],
        }
        return theme_map[value]

    def theme_value_from_label(self, label):
        t = self.current_copy()
        label_map = {
            t["theme_system"]: "System",
            t["theme_dark"]: "Dark",
            t["theme_light"]: "Light",
        }
        return label_map.get(label, "System")

    def format_value_with_unit(self, value, unit):
        text = f"{int(value)} {unit}"
        return self.rtl_text(text) if self.is_rtl() else text

    def format_clock(self, total_seconds):
        seconds = max(0, int(total_seconds))
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"

    def cancel_timer_job(self):
        if self.timer_after_id:
            try:
                self.after_cancel(self.timer_after_id)
            except Exception:
                pass
            self.timer_after_id = None

    def cancel_break_job(self):
        if self.break_after_id:
            try:
                self.after_cancel(self.break_after_id)
            except Exception:
                pass
            self.break_after_id = None

    def destroy_break_overlay(self):
        if self.break_overlay is not None:
            try:
                if self.break_overlay.winfo_exists():
                    self.break_overlay.destroy()
            except Exception:
                pass
        self.break_overlay = None
        self.break_counter_label = None

    def get_focus_remaining(self):
        if not self.session_deadline:
            return self.interval_mins * 60
        return max(0, math.ceil(self.session_deadline - time.monotonic()))

    def get_break_remaining(self):
        if not self.break_deadline:
            return self.break_seconds
        return max(0, math.ceil(self.break_deadline - time.monotonic()))

    def build_status_text(self):
        t = self.current_copy()
        if self.is_on_break:
            return t["status_break"], WARNING_SOFT, WARNING
        if self.is_monitoring:
            return t["status_focus"], SUCCESS_SOFT, SUCCESS
        return t["status_idle"], CARD_SOFT, ACCENT

    def build_badge_text(self):
        t = self.current_copy()
        if self.is_on_break:
            return t["badge_break"]
        if self.is_monitoring:
            return t["badge_focus"]
        return t["badge_idle"]

    def widget_is_alive(self, widget):
        try:
            return widget is not None and bool(widget.winfo_exists())
        except Exception:
            return False

    def attr_widget_is_alive(self, attr):
        return hasattr(self, attr) and self.widget_is_alive(getattr(self, attr))

    def refresh_stats(self):
        done_count, skipped_count = self.get_24h_report()
        for done_attr, skip_attr in (
            ("dashboard_done_value_label", "dashboard_skip_value_label"),
            ("stats_done_value_label", "stats_skip_value_label"),
        ):
            if self.attr_widget_is_alive(done_attr) and self.attr_widget_is_alive(skip_attr):
                getattr(self, done_attr).configure(text=str(done_count))
                getattr(self, skip_attr).configure(text=str(skipped_count))

    def refresh_dashboard(self):
        if getattr(self, "rebuilding_ui", False) or not self.attr_widget_is_alive("timer_value_label"):
            return

        t = self.current_copy()
        status_text, status_bg, status_text_color = self.build_status_text()
        if self.is_on_break:
            timer_text = self.format_clock(self.get_break_remaining())
        elif self.is_monitoring:
            timer_text = self.format_clock(self.get_focus_remaining())
        else:
            timer_text = self.format_clock(self.interval_mins * 60)

        self.hero_badge.configure(text=self.rtl_text(self.build_badge_text()))
        self.title_label.configure(text=self.rtl_text(t["app_title"]))
        self.hero_title_label.configure(text=self.rtl_text(t["hero_title"]))
        self.hero_subtitle_label.configure(text=self.rtl_text(t["hero_subtitle"]))
        self.timer_heading_label.configure(text=self.rtl_text(t["timer_title"]))
        self.timer_hint_label.configure(text=self.rtl_text(t["timer_hint"]))
        self.status_pill.configure(
            text=self.rtl_text(status_text),
            fg_color=status_bg,
            text_color=status_text_color,
        )
        self.timer_value_label.configure(text=timer_text)
        self.summary_focus_value.configure(text=self.format_value_with_unit(self.interval_mins, t["minutes"]))
        self.summary_break_value.configure(text=self.format_value_with_unit(self.break_seconds, t["seconds"]))
        self.summary_friend_value.configure(text=self.rtl_text(self.selected_animal))
        if hasattr(self, "active_companion_name_label"):
            companion = self.get_selected_companion()
            active_img = self.get_companion_image(companion, size=(118, 118))
            self.active_companion_image = active_img
            self.active_companion_name_label.configure(text=self.rtl_text(companion["name"]))
            if hasattr(self, "active_companion_image_label"):
                self.active_companion_image_label.configure(image=active_img, text="" if active_img else companion["name"])
        self.update_button_style()
        self.refresh_stats()

    def schedule_timer_tick(self):
        self.cancel_timer_job()
        self.timer_after_id = self.after(250, self.run_timer_logic)

    def schedule_break_tick(self):
        self.cancel_break_job()
        self.break_after_id = self.after(250, self.run_break_logic)

    def start_monitoring(self):
        self.is_monitoring = True
        self.start_focus_session()

    def stop_monitoring(self):
        self.is_monitoring = False
        self.is_on_break = False
        self.session_deadline = None
        self.break_deadline = None
        self.cancel_timer_job()
        self.cancel_break_job()
        self.destroy_break_overlay()
        self.refresh_dashboard()

    def toggle_monitoring(self):
        if self.is_monitoring:
            self.stop_monitoring()
        else:
            self.start_monitoring()

    def start_focus_session(self):
        self.cancel_timer_job()
        self.cancel_break_job()
        self.destroy_break_overlay()
        self.is_monitoring = True
        self.is_on_break = False
        self.session_deadline = time.monotonic() + (self.interval_mins * 60)
        self.refresh_dashboard()
        self.schedule_timer_tick()

    def run_timer_logic(self):
        self.timer_after_id = None
        if not self.is_monitoring or self.is_on_break or not self.session_deadline:
            return

        remaining = self.get_focus_remaining()
        self.timer_value_label.configure(text=self.format_clock(remaining))

        if remaining <= 0:
            self.open_break_overlay()
            return

        self.schedule_timer_tick()

    def open_break_overlay(self):
        self.cancel_timer_job()
        self.is_on_break = True
        self.break_deadline = time.monotonic() + self.break_seconds
        self.destroy_break_overlay()

        t = self.current_copy()
        overlay = ctk.CTkToplevel(self)
        overlay.attributes("-fullscreen", True, "-topmost", True)
        overlay.configure(fg_color=("#E6F3FF", "#06101D"))
        overlay.focus_force()
        overlay.grab_set()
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

        header = ctk.CTkLabel(
            panel,
            text=self.rtl_text(t["break_title"]),
            font=self.ui_font(26, "bold", "display"),
            text_color=TEXT,
        )
        header.pack(pady=(34, 8))

        hint = ctk.CTkLabel(
            panel,
            text=self.rtl_text(t["break_hint"]),
            font=self.ui_font(14),
            text_color=MUTED,
            wraplength=520,
            justify="center",
        )
        hint.pack(pady=(0, 20))

        message = ctk.CTkLabel(
            panel,
            text=self.rtl_text(random.choice(self.break_messages[self.current_lang])),
            font=self.ui_font(28, "bold", "display"),
            text_color=TEXT,
            wraplength=560,
            justify="center",
        )
        message.pack(pady=(0, 24))

        try:
            ani_img = self.get_companion_image(size=(220, 220))
            if ani_img is None:
                raise ValueError("Companion image could not be loaded")
            self.ani_btn = ctk.CTkButton(
                panel,
                image=ani_img,
                text=self.rtl_text(t["tap_play"]),
                compound="top",
                font=self.ui_font(18, "bold"),
                fg_color="transparent",
                text_color=TEXT,
                hover_color=("#EAF4FF", "#19263B"),
                command=self.move_ani,
            )
            self.ani_btn.image = ani_img
            self.ani_btn.pack(pady=(0, 20))
        except Exception:
            self.ani_btn = None

        self.break_counter_label = ctk.CTkLabel(
            panel,
            text=self.format_clock(self.break_seconds),
            font=self.ui_font(56, "bold", "display"),
            text_color=ACCENT,
        )
        self.break_counter_label.pack(pady=(0, 24))

        skip_btn = ctk.CTkButton(
            panel,
            text=self.rtl_text(t["skip"]),
            fg_color=DANGER,
            hover_color=DANGER_HOVER,
            text_color=BUTTON_TEXT,
            corner_radius=26,
            height=54,
            width=240,
            font=self.ui_font(17, "bold"),
            command=lambda: self.finish_break("skip"),
        )
        skip_btn.pack(pady=(0, 20))

        self.refresh_dashboard()
        self.schedule_break_tick()

    def run_break_logic(self):
        self.break_after_id = None
        if not self.is_monitoring or not self.is_on_break or not self.break_overlay or not self.break_overlay.winfo_exists():
            return

        remaining = self.get_break_remaining()
        if self.break_counter_label is not None:
            self.break_counter_label.configure(text=self.format_clock(remaining))
        self.refresh_dashboard()

        if remaining <= 0:
            self.finish_break("complete")
            return

        self.schedule_break_tick()

    def finish_break(self, action):
        if action in {"complete", "skip"}:
            self.log_event(action)

        self.cancel_break_job()
        self.destroy_break_overlay()
        self.break_deadline = None
        self.is_on_break = False
        self.refresh_stats()

        if self.is_monitoring:
            self.start_focus_session()
        else:
            self.refresh_dashboard()

    def move_ani(self):
        if not self.ani_btn:
            return
        self.ani_btn.place_forget()
        self.ani_btn.place(
            relx=random.uniform(0.24, 0.76),
            rely=random.uniform(0.34, 0.64),
            anchor="center",
        )

    def update_int_val(self, value):
        self.interval_mins = int(value)
        self.refresh_dashboard()

    def update_dur_val(self, value):
        self.break_seconds = int(value)
        self.refresh_dashboard()

    def change_animal(self, choice):
        self.selected_animal = choice
        self.refresh_dashboard()

    def change_theme_live(self, label):
        self.current_theme = self.theme_value_from_label(label)
        ctk.set_appearance_mode(self.current_theme.lower())
        self.set_app_icon()
        self.setup_ui()

    def change_lang_live(self, language):
        self.current_lang = language
        self.setup_ui()

    def update_button_style(self):
        t = self.current_copy()
        is_active = self.is_monitoring
        text = t["stop"] if is_active else t["start"]
        fg_color = DANGER if is_active else ACCENT
        hover_color = DANGER_HOVER if is_active else ACCENT_HOVER
        self.btn_main.configure(
            text=self.rtl_text(text),
            fg_color=fg_color,
            hover_color=hover_color,
            text_color=BUTTON_TEXT,
        )

    def create_stat_card(self, parent, title, value, accent_color):
        justify, anchor = self.text_align()
        card = ctk.CTkFrame(parent, fg_color=CARD_BG, corner_radius=24, border_width=1, border_color=BORDER)
        card.pack(side="left", expand=True, fill="x", padx=6)

        stripe = ctk.CTkFrame(card, fg_color=accent_color, height=4, corner_radius=999)
        stripe.pack(fill="x", padx=14, pady=(14, 10))

        title_label = ctk.CTkLabel(
            card,
            text=self.rtl_text(title),
            font=self.ui_font(12, "bold"),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        )
        title_label.pack(fill="x", padx=16)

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

    def create_summary_chip(self, parent, title, value, accent_color):
        justify, anchor = self.text_align()
        chip = ctk.CTkFrame(parent, fg_color=CARD_MUTED, corner_radius=20, border_width=1, border_color=BORDER)
        chip.pack(side="left", expand=True, fill="x", padx=4)

        dot = ctk.CTkFrame(chip, fg_color=accent_color, width=10, height=10, corner_radius=999)
        dot.pack(anchor=anchor, padx=14, pady=(14, 6))

        title_label = ctk.CTkLabel(
            chip,
            text=self.rtl_text(title),
            font=self.ui_font(11, "bold"),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        )
        title_label.pack(fill="x", padx=14)

        value_label = ctk.CTkLabel(
            chip,
            text=self.rtl_text(value),
            font=self.ui_font(16, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        )
        value_label.pack(fill="x", padx=14, pady=(2, 14))
        return value_label

    def create_slider_setting(self, parent, title, value, from_, to, unit, accent_color, command):
        justify, anchor = self.text_align()

        block = ctk.CTkFrame(parent, fg_color=CARD_MUTED, corner_radius=22, border_width=1, border_color=BORDER)
        block.pack(fill="x", padx=20, pady=(0, 12))

        head = ctk.CTkFrame(block, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(16, 10))

        ctk.CTkLabel(
            head,
            text=self.rtl_text(title),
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
            command=lambda v: self.on_slider_change(v, unit, value_label, command),
        )
        slider.set(value)
        slider.pack(fill="x", padx=16, pady=(0, 16))

    def on_slider_change(self, value, unit, label, command):
        command(value)
        label.configure(text=self.format_value_with_unit(value, unit))

    def create_option_setting(self, parent, title, values, current_value, command):
        justify, anchor = self.text_align()

        block = ctk.CTkFrame(parent, fg_color=CARD_MUTED, corner_radius=22, border_width=1, border_color=BORDER)
        block.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(
            block,
            text=self.rtl_text(title),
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

    def create_switch_setting(self, parent, title):
        block = ctk.CTkFrame(parent, fg_color=CARD_MUTED, corner_radius=22, border_width=1, border_color=BORDER)
        block.pack(fill="x", padx=20, pady=(0, 12))

        self.startup_switch = ctk.CTkSwitch(
            block,
            text=self.rtl_text(title),
            font=self.ui_font(13, "bold"),
            text_color=TEXT,
            button_color=ACCENT,
            progress_color=SUCCESS,
            command=self.toggle_startup_registry,
        )
        self.startup_switch.pack(fill="x", padx=16, pady=16)
        if self.is_startup_enabled():
            self.startup_switch.select()

    def select_companion_for_edit(self, name=None):
        name = name or self.selected_animal
        companion = next((c for c in self.companions if c["name"] == name), None)
        if companion is None:
            return

        self.selected_animal = companion["name"]
        self.editing_companion_id = companion["id"]
        self.form_image_path = None

        if self.attr_widget_is_alive("companion_name_entry"):
            self.companion_name_entry.delete(0, "end")
            self.companion_name_entry.insert(0, companion["name"])

        if self.attr_widget_is_alive("companion_image_label"):
            self.companion_image_label.configure(text=os.path.basename(companion["light_image_path"]))

        if self.attr_widget_is_alive("companion_preview_label"):
            preview = self.get_companion_image(companion, size=(150, 150))
            self.companion_preview_image = preview
            self.companion_preview_label.configure(image=preview, text="" if preview else companion["name"])

        if self.attr_widget_is_alive("companion_status_label"):
            t = self.current_copy()
            badge = t["builtin_companion"] if companion["is_builtin"] else t["custom_companion"]
            self.companion_status_label.configure(text=self.rtl_text(f"{t['selected_companion']} · {badge}"))

        if not getattr(self, "rebuilding_ui", False):
            self.refresh_dashboard()

    def start_new_companion(self):
        t = self.current_copy()
        self.editing_companion_id = None
        self.form_image_path = None
        self.companion_name_entry.delete(0, "end")
        self.companion_image_label.configure(text=self.rtl_text(t["no_image"]))
        self.companion_preview_label.configure(image=None, text="+")
        self.companion_status_label.configure(text=self.rtl_text(t["custom_companion"]))

    def choose_companion_image(self):
        t = self.current_copy()
        path = filedialog.askopenfilename(
            title=t["choose_image"],
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.webp *.gif *.bmp"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return

        self.form_image_path = path
        self.companion_image_label.configure(text=os.path.basename(path))
        try:
            preview = make_single_ctk_image(path, (150, 150))
            self.companion_preview_image = preview
            self.companion_preview_label.configure(image=preview, text="")
        except Exception:
            messagebox.showerror("Save My Eye", "This image could not be opened.")

    def save_companion(self):
        t = self.current_copy()
        name = self.companion_name_entry.get().strip()
        if not name:
            messagebox.showwarning("Save My Eye", t["name_required"])
            return
        if self.editing_companion_id is None and not self.form_image_path:
            messagebox.showwarning("Save My Eye", t["image_required"])
            return

        image_path = self.copy_companion_image(self.form_image_path) if self.form_image_path else None
        try:
            with self.db_connect() as conn:
                if self.editing_companion_id is None:
                    conn.execute(
                        """
                        INSERT INTO companions
                            (name, light_image_path, dark_image_path, is_builtin, created_at)
                        VALUES (?, ?, ?, 0, ?)
                        """,
                        (name, image_path, image_path, datetime.now().isoformat()),
                    )
                elif image_path:
                    conn.execute(
                        """
                        UPDATE companions
                        SET name = ?, light_image_path = ?, dark_image_path = ?
                        WHERE id = ?
                        """,
                        (name, image_path, image_path, self.editing_companion_id),
                    )
                else:
                    conn.execute(
                        "UPDATE companions SET name = ? WHERE id = ?",
                        (name, self.editing_companion_id),
                    )
        except sqlite3.IntegrityError:
            messagebox.showwarning("Save My Eye", "A companion with that name already exists.")
            return

        self.selected_animal = name
        self.refresh_companion_cache()
        self.setup_ui()
        self.tabs.set(t["tab_companions"])
        self.select_companion_for_edit(name)

    def delete_companion(self):
        t = self.current_copy()
        if len(self.companions) <= 1:
            messagebox.showwarning("Save My Eye", t["cannot_delete_last"])
            return

        companion = next((c for c in self.companions if c["id"] == self.editing_companion_id), None)
        if companion is None:
            return

        with self.db_connect() as conn:
            conn.execute("DELETE FROM companions WHERE id = ?", (companion["id"],))

        image_path = companion["light_image_path"]
        if os.path.isabs(image_path):
            try:
                common = os.path.commonpath([self.companion_image_dir, image_path])
                if common == self.companion_image_dir and os.path.exists(image_path):
                    os.remove(image_path)
            except Exception:
                pass

        self.refresh_companion_cache()
        self.selected_animal = self.companions[0]["name"]
        self.setup_ui()
        self.tabs.set(t["tab_companions"])
        self.select_companion_for_edit(self.selected_animal)

    def build_dashboard_tab(self, tab):
        t = self.current_copy()
        justify, anchor = self.text_align()
        done_count, skipped_count = self.get_24h_report()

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
            text=self.rtl_text(t["app_title"]),
            font=self.ui_font(18, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        )
        self.title_label.pack(fill="x")

        self.hero_title_label = ctk.CTkLabel(
            hero_text,
            text=self.rtl_text(t["hero_title"]),
            font=self.ui_font(25, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
            wraplength=420,
        )
        self.hero_title_label.pack(fill="x", pady=(4, 8))

        self.hero_subtitle_label = ctk.CTkLabel(
            hero_text,
            text=self.rtl_text(t["hero_subtitle"]),
            font=self.ui_font(13),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
            wraplength=420,
        )
        self.hero_subtitle_label.pack(fill="x", pady=(0, 8))

        if self.logo_image:
            hero_logo = ctk.CTkLabel(hero_top, image=self.logo_image, text="")
            hero_logo.pack(side="left" if self.is_rtl() else "right", padx=(14, 0))

        stats_row = ctk.CTkFrame(hero, fg_color="transparent")
        stats_row.pack(fill="x", padx=12, pady=(4, 12))
        self.dashboard_done_value_label = self.create_stat_card(stats_row, t["done"], done_count, SUCCESS)
        self.dashboard_skip_value_label = self.create_stat_card(stats_row, t["skipped"], skipped_count, WARNING)

        companion = self.get_selected_companion()
        companion_card = ctk.CTkFrame(hero, fg_color=CARD_BG, corner_radius=18, border_width=1, border_color=BORDER)
        companion_card.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        active_img = self.get_companion_image(companion, size=(118, 118))
        self.active_companion_image = active_img
        self.active_companion_image_label = ctk.CTkLabel(companion_card, image=active_img, text="" if active_img else companion["name"])
        self.active_companion_image_label.pack(side="left", padx=20, pady=16)
        companion_text = ctk.CTkFrame(companion_card, fg_color="transparent")
        companion_text.pack(side="left", fill="both", expand=True, padx=(0, 18), pady=16)
        ctk.CTkLabel(
            companion_text,
            text=self.rtl_text(t["friend_chip"]),
            font=self.ui_font(12, "bold"),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x")
        self.active_companion_name_label = ctk.CTkLabel(
            companion_text,
            text=self.rtl_text(companion["name"]),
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
            text=self.rtl_text(t["timer_title"]),
            font=self.ui_font(16, "bold"),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        )
        self.timer_heading_label.pack(fill="x", padx=26, pady=(26, 8))

        self.status_pill = ctk.CTkLabel(
            timer_card,
            text="",
            font=self.ui_font(11, "bold"),
            corner_radius=999,
            padx=12,
            pady=6,
        )
        self.status_pill.pack(anchor=anchor, padx=26)

        self.timer_value_label = ctk.CTkLabel(
            timer_card,
            text="20:00",
            font=self.ui_font(78, "bold", "display"),
            text_color=TEXT,
        )
        self.timer_value_label.pack(pady=(34, 8))

        self.timer_hint_label = ctk.CTkLabel(
            timer_card,
            text=self.rtl_text(t["timer_hint"]),
            font=self.ui_font(13),
            text_color=MUTED,
            wraplength=410,
            justify="center",
        )
        self.timer_hint_label.pack(pady=(0, 18))

        chip_row = ctk.CTkFrame(timer_card, fg_color="transparent")
        chip_row.pack(fill="x", padx=18, pady=(0, 18))

        self.summary_focus_value = self.create_summary_chip(chip_row, t["focus_chip"], f"{self.interval_mins} {t['minutes']}", ACCENT)
        self.summary_break_value = self.create_summary_chip(chip_row, t["break_chip"], f"{self.break_seconds} {t['seconds']}", SUCCESS)
        self.summary_friend_value = self.create_summary_chip(chip_row, t["friend_chip"], self.selected_animal, WARNING)

        self.btn_main = ctk.CTkButton(
            timer_card,
            text=self.rtl_text(t["start"]),
            height=58,
            corner_radius=20,
            font=self.ui_font(17, "bold"),
            command=self.toggle_monitoring,
        )
        self.btn_main.pack(fill="x", padx=26, pady=(4, 26))

    def build_companions_tab(self, tab):
        t = self.current_copy()
        justify, anchor = self.text_align()
        names = [c["name"] for c in self.companions]

        tab.grid_columnconfigure(0, weight=1, uniform="companions")
        tab.grid_columnconfigure(1, weight=1, uniform="companions")
        tab.grid_rowconfigure(0, weight=1)

        library = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        library.grid(row=0, column=0, sticky="nsew", padx=(8, 6), pady=8)

        ctk.CTkLabel(
            library,
            text=self.rtl_text(t["companion_library"]),
            font=self.ui_font(22, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(22, 4))
        ctk.CTkLabel(
            library,
            text=self.rtl_text(t["companion_hint"]),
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
        self.companion_select_menu.set(self.selected_animal)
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
        self.companion_status_label = ctk.CTkLabel(
            preview_card,
            text="",
            font=self.ui_font(13, "bold"),
            text_color=MUTED,
        )
        self.companion_status_label.pack(pady=(0, 24))

        form = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        form.grid(row=0, column=1, sticky="nsew", padx=(6, 8), pady=8)

        ctk.CTkLabel(
            form,
            text=self.rtl_text(t["edit_companion"]),
            font=self.ui_font(22, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(22, 18))

        ctk.CTkLabel(
            form,
            text=self.rtl_text(t["companion_name"]),
            font=self.ui_font(13, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(0, 8))
        self.companion_name_entry = ctk.CTkEntry(form, height=42, corner_radius=14, font=self.ui_font(14))
        self.companion_name_entry.pack(fill="x", padx=22, pady=(0, 16))

        ctk.CTkLabel(
            form,
            text=self.rtl_text(t["companion_image"]),
            font=self.ui_font(13, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(0, 8))
        image_row = ctk.CTkFrame(form, fg_color="transparent")
        image_row.pack(fill="x", padx=22, pady=(0, 18))
        self.companion_image_label = ctk.CTkLabel(
            image_row,
            text=self.rtl_text(t["no_image"]),
            font=self.ui_font(12),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        )
        self.companion_image_label.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            image_row,
            text=self.rtl_text(t["choose_image"]),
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
            text=self.rtl_text(t["save_companion"]),
            height=46,
            corner_radius=16,
            fg_color=SUCCESS,
            hover_color="#16A34A",
            font=self.ui_font(14, "bold"),
            command=self.save_companion,
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(
            action_row,
            text=self.rtl_text(t["new_companion"]),
            height=46,
            corner_radius=16,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            font=self.ui_font(14, "bold"),
            command=self.start_new_companion,
        ).pack(side="left", fill="x", expand=True, padx=6)
        ctk.CTkButton(
            action_row,
            text=self.rtl_text(t["delete_companion"]),
            height=46,
            corner_radius=16,
            fg_color=DANGER,
            hover_color=DANGER_HOVER,
            font=self.ui_font(14, "bold"),
            command=self.delete_companion,
        ).pack(side="left", fill="x", expand=True, padx=(6, 0))

        self.select_companion_for_edit(self.selected_animal)

    def build_settings_tab(self, tab):
        t = self.current_copy()
        justify, anchor = self.text_align()

        tab.grid_columnconfigure(0, weight=1, uniform="settings")
        tab.grid_columnconfigure(1, weight=1, uniform="settings")
        tab.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 6), pady=8)
        right = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 8), pady=8)

        for parent, title, hint in ((left, t["settings"], t["settings_hint"]), (right, t["choose_animal"], t["friend_chip"])):
            ctk.CTkLabel(
                parent,
                text=self.rtl_text(title),
                font=self.ui_font(20, "bold", "display"),
                text_color=TEXT,
                anchor=anchor,
                justify=justify,
            ).pack(fill="x", padx=20, pady=(18, 4))
            ctk.CTkLabel(
                parent,
                text=self.rtl_text(hint),
                font=self.ui_font(12),
                text_color=MUTED,
                anchor=anchor,
                justify=justify,
            ).pack(fill="x", padx=20, pady=(0, 14))

        self.create_slider_setting(left, t["interval"], self.interval_mins, 1, 60, t["minutes"], ACCENT, self.update_int_val)
        self.create_slider_setting(left, t["break_dur"], self.break_seconds, 10, 120, t["seconds"], SUCCESS, self.update_dur_val)
        self.create_switch_setting(left, t["startup"])

        self.create_option_setting(right, t["choose_animal"], [c["name"] for c in self.companions], self.selected_animal, self.change_animal)
        self.create_option_setting(
            right,
            t["theme"],
            [t["theme_system"], t["theme_dark"], t["theme_light"]],
            self.translate_theme_value(self.current_theme),
            self.change_theme_live,
        )
        self.create_option_setting(right, t["lang"], ["English", "Persian"], self.current_lang, self.change_lang_live)

    def build_stats_tab(self, tab):
        t = self.current_copy()
        justify, anchor = self.text_align()
        done_count, skipped_count = self.get_24h_report()

        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(tab, fg_color=CARD_SOFT, corner_radius=22, border_width=1, border_color=BORDER)
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 6))
        ctk.CTkLabel(
            header,
            text=self.rtl_text(t["stats_title"]),
            font=self.ui_font(22, "bold", "display"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(18, 4))
        ctk.CTkLabel(
            header,
            text=self.rtl_text(t["stats_hint"]),
            font=self.ui_font(13),
            text_color=MUTED,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=22, pady=(0, 18))

        body = ctk.CTkFrame(tab, fg_color=CARD_BG, corner_radius=22, border_width=1, border_color=BORDER)
        body.grid(row=1, column=0, sticky="nsew", padx=8, pady=(6, 8))

        stats_row = ctk.CTkFrame(body, fg_color="transparent")
        stats_row.pack(fill="x", padx=16, pady=(22, 18))
        self.stats_done_value_label = self.create_stat_card(stats_row, t["done"], done_count, SUCCESS)
        self.stats_skip_value_label = self.create_stat_card(stats_row, t["skipped"], skipped_count, WARNING)

        info = ctk.CTkFrame(body, fg_color=CARD_MUTED, corner_radius=18, border_width=1, border_color=BORDER)
        info.pack(fill="x", padx=22, pady=(0, 22))
        ctk.CTkLabel(
            info,
            text=self.rtl_text(f"{len(self.companions)} companions · SQLite: {os.path.basename(self.db_file)}"),
            font=self.ui_font(14, "bold"),
            text_color=TEXT,
            anchor=anchor,
            justify=justify,
        ).pack(fill="x", padx=18, pady=(18, 6))
        contact = ctk.CTkLabel(
            info,
            text=self.rtl_text(t["contact"]),
            font=self.ui_font(12, "underline"),
            text_color=MUTED,
            cursor="hand2",
            anchor=anchor,
            justify=justify,
        )
        contact.pack(fill="x", padx=18, pady=(0, 18))
        contact.bind("<Button-1>", lambda e: webbrowser.open("mailto:miralaienegar@gmail.com"))

    def setup_ui(self):
        self.rebuilding_ui = True
        for widget in self.winfo_children():
            widget.destroy()

        t = self.current_copy()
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

        dashboard_tab = self.tabs.add(t["tab_dashboard"])
        companions_tab = self.tabs.add(t["tab_companions"])
        settings_tab = self.tabs.add(t["tab_settings"])
        stats_tab = self.tabs.add(t["tab_stats"])

        self.build_dashboard_tab(dashboard_tab)
        self.build_companions_tab(companions_tab)
        self.build_settings_tab(settings_tab)
        self.build_stats_tab(stats_tab)
        self.tabs.set(t["tab_dashboard"])

        self.rebuilding_ui = False
        self.refresh_dashboard()


if __name__ == "__main__":
    app = SaveMyEye()
    app.mainloop()
