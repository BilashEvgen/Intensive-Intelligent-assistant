import json
import os
import time

SETTINGS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ui_settings.json"
)

THEMES = {
    "dark": {
        "title": "Темна",
        "bg_css": "#17181c",
        "panel": "#1e2025",
        "border": "#2c2f36",
        "text": "#e9ebef",
        "muted": "#8b909a",
        "input": "#1e2025",
        "accent": "#4a6f99",
        "icon": "#c9ccd3",
        "hover": "#2c2f36",
        "user": "#2b5278",
        "assistant": "#33363d",
    },
    "light": {
        "title": "Світла",
        "bg_css": "#f1f3f7",
        "panel": "#ffffff",
        "border": "#d8dce4",
        "text": "#1d2230",
        "muted": "#6c7280",
        "input": "#ffffff",
        "accent": "#5b9bea",
        "icon": "#4a5160",
        "hover": "#e6e9f0",
        "user": "#cfe3fb",
        "assistant": "#e4e7ed",
    },
    "night": {
        "title": "Нічна",
        "bg_css": ("qlineargradient(x1:0, y1:0, x2:1, y2:1, " "stop:0 #1c0f3d, stop:0.5 #3b1a78, stop:1 #0e3a63)"),
        "panel": "rgba(12, 6, 38, 0.55)",
        "border": "rgba(180, 150, 255, 0.25)",
        "text": "#efeaff",
        "muted": "#a79ccf",
        "input": "rgba(12, 6, 38, 0.55)",
        "accent": "#a98bff",
        "icon": "#d9ceff",
        "hover": "rgba(255, 255, 255, 0.12)",
        "user": "#7b4bdb",
        "assistant": "#2a2060",
    },
}
DEFAULT_THEME = "dark"

BASE_SPECS = {
    "dark": {"bg": "#17181c", "bg2": None, "panel": "#1e2025", "text": "#e9ebef", "accent": "#4a6f99", "user": "#2b5278", "assistant": "#33363d"},
    "light": {"bg": "#f1f3f7", "bg2": None, "panel": "#ffffff", "text": "#1d2230", "accent": "#5b9bea", "user": "#cfe3fb", "assistant": "#e4e7ed"},
    "night": {"bg": "#1c0f3d", "bg2": "#0e3a63", "panel": "#150c33", "text": "#efeaff", "accent": "#a98bff", "user": "#7b4bdb", "assistant": "#2a2060"},
}
SPEC_KEYS = ("bg", "bg2", "panel", "text", "accent", "user", "assistant")


def rgb(hex_color: str):
    c = hex_color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1: str, c2: str, t: float) -> str:
    """Суміш двох кольорів: t=0 - перший, t=1 - другий."""
    a, b = rgb(c1), rgb(c2)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def palette_from_spec(spec: dict) -> dict:
    """Повна палітра теми з кількох базових кольорів (решта розраховується)."""
    bg, bg2 = spec["bg"], spec.get("bg2")
    bg_css = (f"qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {bg}, stop:1 {bg2})" if bg2 else bg)
    panel, text = spec["panel"], spec["text"]
    return {
        "title": spec.get("name", "Моя тема"),
        "bg_css": bg_css,
        "panel": panel,
        "border": mix(panel, text, 0.18),
        "text": text,
        "muted": mix(text, panel, 0.5),
        "input": panel,
        "accent": spec["accent"],
        "icon": mix(text, panel, 0.15),
        "hover": mix(panel, text, 0.14),
        "user": spec["user"],
        "assistant": spec["assistant"],
    }


class UiSettings:
    """Тема, власні теми та власні кольори повідомлень (None = колір з теми)."""

    def __init__(self):
        self.theme = DEFAULT_THEME
        self.user_color = None
        self.assistant_color = None
        self.custom_themes = {}
        self.load()

    def load(self):
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        customs = data.get("custom_themes")
        if isinstance(customs, dict):
            for key, spec in customs.items():
                try:
                    palette_from_spec(spec)
                except Exception:
                    continue
                self.custom_themes[key] = spec
        if data.get("theme") in self.themes:
            self.theme = data["theme"]
        self.user_color = data.get("user_color") or None
        self.assistant_color = data.get("assistant_color") or None

    def save(self):
        try:
            os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump(
                    {"theme": self.theme, "user_color": self.user_color,
                    "assistant_color": self.assistant_color,
                    "custom_themes": self.custom_themes},
                    f, ensure_ascii=False, indent=2,
                )
        except OSError:
            pass

    @property
    def themes(self) -> dict:
        """Усі теми: вбудовані + власні (key -> палітра)."""
        result = dict(THEMES)
        for key, spec in self.custom_themes.items():
            result[key] = palette_from_spec(spec)
        return result

    def is_custom(self, key: str) -> bool:
        return key in self.custom_themes

    def spec_of(self, key: str) -> dict:
        """Базові кольори теми (для редактора)."""
        if key in self.custom_themes:
            return dict(self.custom_themes[key])
        return dict(BASE_SPECS.get(key, BASE_SPECS[DEFAULT_THEME]), name="")

    def add_custom(self, spec: dict) -> str:
        key = f"custom-{int(time.time() * 1000)}"
        self.custom_themes[key] = spec
        return key

    def delete_custom(self, key: str):
        self.custom_themes.pop(key, None)
        if self.theme == key:
            self.theme = DEFAULT_THEME

    @property
    def palette(self) -> dict:
        return self.themes.get(self.theme) or THEMES[DEFAULT_THEME]

    @property
    def effective_user_color(self) -> str:
        return self.user_color or self.palette["user"]

    @property
    def effective_assistant_color(self) -> str:
        return self.assistant_color or self.palette["assistant"]


def text_color_for(hex_color: str) -> str:
    """Світлий або темний текст - залежно від яскравості фону бульбашки."""
    c = hex_color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    try:
        r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return "#ffffff"
    return "#1d2230" if (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.6 else "#ffffff"


def build_style(pal: dict) -> str:
    return f"""
QMainWindow, QWidget#root {{ background: {pal['bg_css']}; }}
QWidget {{ color: {pal['text']}; font-size: 14px; }}
QFrame#sidebar, QFrame#rightPanel {{ background: {pal['panel']}; border: none; }}
QFrame#vline, QFrame#hline {{ background: {pal['border']}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QStackedWidget {{ background: transparent; }}
QPushButton#sideBtn {{
    background: transparent; border: 1px solid {pal['border']}; border-radius: 10px;
    min-width: 40px; max-width: 40px; min-height: 40px; max-height: 40px;
}}
QPushButton#sideBtn:hover {{ background: {pal['hover']}; }}
QPushButton#sideBtn:checked {{ border: 2px solid {pal['accent']}; }}
QLineEdit {{
    background: {pal['input']}; border: 1px solid {pal['border']}; border-radius: 14px;
    padding: 12px 16px; color: {pal['text']}; selection-background-color: {pal['accent']};
}}
QLineEdit:focus {{ border: 1px solid {pal['accent']}; }}
QLabel#pageTitle {{ font-size: 22px; font-weight: bold; background: transparent; }}
QLabel#sectionTitle {{ font-size: 15px; font-weight: bold; background: transparent; }}
QLabel#muted {{ color: {pal['muted']}; background: transparent; }}
QLabel#rowLabel {{ background: transparent; }}
QPushButton#flatBtn {{
    background: transparent; border: 1px solid {pal['border']}; border-radius: 8px; padding: 6px 12px;
}}
QPushButton#flatBtn:hover {{ background: {pal['hover']}; }}
QFrame#previewBox {{ background: {pal['panel']}; border: 1px solid {pal['border']}; border-radius: 14px; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {pal['border']}; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {pal['border']}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}
QPushButton#playBtn, QPushButton#stopBtn {{
    background: transparent; border: 1px solid {pal['border']}; border-radius: 10px;
    min-width: 40px; max-width: 40px; min-height: 40px; max-height: 40px;
}}
QPushButton#playBtn:hover {{ background: {pal['hover']}; border: 1px solid {pal['accent']}; }}
QPushButton#playBtn:disabled {{ border: 1px solid {pal['border']}; }}
QPushButton#stopBtn {{ border: 2px solid #d9534f; }}
QPushButton#stopBtn:hover {{ background: rgba(217, 83, 79, 0.25); }}
QPushButton#stopBtn:disabled {{ border: 2px solid {pal['border']}; }}
QLabel#timerLabel {{ color: {pal['text']}; background: transparent; font-size: 13px; font-weight: bold; }}
QPushButton#letterBtn {{
    background: transparent; border: 1px solid {pal['border']}; border-radius: 6px;
    min-width: 26px; padding: 3px 5px; font-size: 12px;
}}
QPushButton#letterBtn:hover {{ background: {pal['hover']}; }}
QPushButton#letterBtn:checked {{ background: {pal['accent']}; border: 1px solid {pal['accent']}; color: #ffffff; }}
QPushButton#accentBtn {{
    background: {pal['accent']}; color: #ffffff; border: none; border-radius: 8px; padding: 7px 14px; font-weight: bold;
}}
QPushButton#accentBtn:disabled {{ background: {pal['border']}; color: {pal['muted']}; }}
QPushButton:disabled {{ color: {pal['muted']}; }}
QListWidget, QTableWidget {{
    background: {pal['panel']}; border: 1px solid {pal['border']}; border-radius: 10px; outline: none;
    gridline-color: {pal['border']}; selection-background-color: {pal['accent']}; selection-color: #ffffff;
}}
QListWidget::item {{ padding: 7px 10px; border-radius: 6px; }}
QHeaderView::section {{
    background: {pal['hover']}; color: {pal['text']}; border: none; border-bottom: 1px solid {pal['border']}; padding: 6px 8px;
}}
QTableCornerButton::section {{ background: {pal['hover']}; border: none; }}
QComboBox {{
    background: {pal['input']}; border: 1px solid {pal['border']}; border-radius: 10px; padding: 7px 12px; color: {pal['text']};
}}
QComboBox QAbstractItemView {{ background: {pal['panel']}; color: {pal['text']}; selection-background-color: {pal['accent']}; }}
QCheckBox {{ background: transparent; spacing: 8px; }}
QMenu {{ background: {pal['panel']}; color: {pal['text']}; border: 1px solid {pal['border']}; }}
QMenu::item:selected {{ background: {pal['accent']}; color: #ffffff; }}
"""
