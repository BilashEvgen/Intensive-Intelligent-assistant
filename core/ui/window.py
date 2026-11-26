import html
import math
import re
import sys

from PyQt6.QtCore import QObject, QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QColorDialog, QDialog, QDialogButtonBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton, QScrollArea,
    QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

from core.ui.controls import ControlPanel
from core.ui.runner import AssistantRunner
from core.ui.theme import SPEC_KEYS, UiSettings, build_style, mix, palette_from_spec, text_color_for
from core.voice import voice_engine

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

CONSOLE_ONLY_PREFIXES = (
    "Здогад щодо слова",
    "Варіанти для",
    "Індекс файлів",
)


def make_icon(kind: str, color: str, size: int = 24) -> QIcon:
    """Малює контурну іконку ('home' або 'settings') без зовнішніх файлів."""
    scale = 3
    pix = QPixmap(size * scale, size * scale)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(scale * size / 24, scale * size / 24)
    pen = QPen(QColor(color), 1.8)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if kind in ("mic", "mic_off"):
        p.drawRoundedRect(QRectF(9, 3, 6, 11), 3, 3)
        p.drawArc(QRectF(5.5, 7, 13, 11), 180 * 16, 180 * 16)
        p.drawLine(QPointF(12, 18), QPointF(12, 21))
        p.drawLine(QPointF(8.5, 21), QPointF(15.5, 21))
        if kind == "mic_off":
            p.drawLine(QPointF(4, 3.5), QPointF(20, 20.5))
    elif kind == "stop":
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(5.5, 5.5, 13, 13), 2.5, 2.5)
    elif kind == "table":
        p.drawRoundedRect(QRectF(3.5, 5, 17, 14), 2.5, 2.5)
        p.drawLine(QPointF(3.5, 10), QPointF(20.5, 10))
        p.drawLine(QPointF(3.5, 14.5), QPointF(20.5, 14.5))
        p.drawLine(QPointF(10, 10), QPointF(10, 19))
    elif kind == "home":
        path = QPainterPath()
        path.moveTo(2.5, 11.5)
        path.lineTo(12, 3.5)
        path.lineTo(21.5, 11.5)
        p.drawPath(path)
        body = QPainterPath()
        body.moveTo(5, 10)
        body.lineTo(5, 20.5)
        body.lineTo(19, 20.5)
        body.lineTo(19, 10)
        p.drawPath(body)
        door = QPainterPath()
        door.moveTo(10, 20.5)
        door.lineTo(10, 14.5)
        door.lineTo(14, 14.5)
        door.lineTo(14, 20.5)
        p.drawPath(door)
    else:
        points = []
        teeth, r_out, r_in = 8, 10.0, 7.6
        for k in range(teeth):
            a = 2 * math.pi * k / teeth
            for da, r in ((-0.30, r_in), (-0.17, r_out), (0.17, r_out), (0.30, r_in)):
                points.append(QPointF(12 + r * math.cos(a + da), 12 + r * math.sin(a + da)))
        p.drawPolygon(QPolygonF(points))
        p.drawEllipse(QPointF(12, 12), 3.2, 3.2)

    p.end()
    return QIcon(pix)


COLOR_DIALOG_STYLE = """
QColorDialog { background: #f0f0f0; }
QColorDialog QLabel { color: #000000; background: transparent; }
QColorDialog QSpinBox, QColorDialog QLineEdit {
    background: #ffffff; color: #000000; border: 1px solid #a0a0a0; border-radius: 4px;
    padding: 2px 4px; selection-background-color: #3b82f6; selection-color: #ffffff;
}
QColorDialog QPushButton {
    background: #e1e1e1; color: #000000; border: 1px solid #adadad; border-radius: 4px; padding: 5px 14px;
}
QColorDialog QPushButton:hover { background: #d0d0d0; }
QColorDialog QPushButton:default { border: 1px solid #0078d4; }
"""


DIALOG_STYLE = COLOR_DIALOG_STYLE + """
QDialog { background: #f0f0f0; }
QDialog QLabel { color: #000000; background: transparent; }
QDialog QCheckBox { color: #000000; background: transparent; }
QDialog QLineEdit {
    background: #ffffff; color: #000000; border: 1px solid #a0a0a0; border-radius: 4px; padding: 4px 6px;
}
QDialog QPushButton#plain {
    background: #e1e1e1; color: #000000; border: 1px solid #adadad; border-radius: 4px; padding: 5px 14px;
}
QDialog QPushButton#plain:hover { background: #d0d0d0; }
QDialog QPushButton { color: #000000; }
"""

EDITOR_FIELDS = (
    ("bg", "Фон"),
    ("bg2", "Другий колір градієнта"),
    ("panel", "Панелі та поле вводу"),
    ("text", "Текст"),
    ("accent", "Акцент (рамки, виділення)"),
    ("user", "Ваші повідомлення"),
    ("assistant", "Повідомлення асистента"),
)


class ThemeEditor(QDialog):
    """Створення та редагування власної теми."""

    def __init__(self, spec: dict, parent=None, title="Нова тема"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setStyleSheet(DIALOG_STYLE)
        self.setMinimumWidth(460)
        self.colors = {k: spec.get(k) for k in SPEC_KEYS}
        self.gradient = bool(self.colors.get("bg2"))
        if not self.colors["bg2"]:
            self.colors["bg2"] = "#3b1a78"
        self.swatches = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Назва теми"))
        self.name_edit = QLineEdit(spec.get("name") or "")
        self.name_edit.setPlaceholderText("Моя тема")
        self.name_edit.setMaxLength(20)
        name_row.addWidget(self.name_edit, 1)
        layout.addLayout(name_row)

        for key, caption in EDITOR_FIELDS:
            row = QHBoxLayout()
            if key == "bg2":
                self.gradient_check = QCheckBox("Градієнт (другий колір)")
                self.gradient_check.setChecked(self.gradient)
                self.gradient_check.toggled.connect(self.toggle_gradient)
                row.addWidget(self.gradient_check)
            else:
                label = QLabel(caption)
                label.setMinimumWidth(190)
                row.addWidget(label)
            swatch = QPushButton()
            swatch.setFixedSize(56, 28)
            swatch.setCursor(Qt.CursorShape.PointingHandCursor)
            swatch.clicked.connect(lambda _=False, k=key: self.pick(k))
            self.swatches[key] = swatch
            row.addWidget(swatch)
            row.addStretch(1)
            layout.addLayout(row)

        self.preview = QFrame()
        self.preview.setObjectName("themePreview")
        self.preview.setFixedHeight(150)
        pv = QVBoxLayout(self.preview)
        pv.setContentsMargins(14, 12, 14, 12)
        pv.setSpacing(6)
        self.pv_assistant = QLabel("Привіт! Це моя тема")
        self.pv_user = QLabel("Виглядає чудово")
        self.pv_input = QLabel("Введіть команду…")
        row_a, row_u = QHBoxLayout(), QHBoxLayout()
        row_a.addWidget(self.pv_assistant)
        row_a.addStretch(1)
        row_u.addStretch(1)
        row_u.addWidget(self.pv_user)
        pv.addLayout(row_a)
        pv.addLayout(row_u)
        pv.addStretch(1)
        pv.addWidget(self.pv_input)
        layout.addWidget(self.preview)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.refresh()

    def toggle_gradient(self, checked: bool):
        self.gradient = checked
        self.refresh()

    def pick(self, key: str):
        dialog = make_color_dialog(QColor(self.colors[key]), self)
        if dialog.exec() and dialog.selectedColor().isValid():
            self.colors[key] = dialog.selectedColor().name()
            self.refresh()

    def refresh(self):
        spec = self.spec()
        for key, swatch in self.swatches.items():
            swatch.setStyleSheet(
                f"background: {self.colors[key]}; border: 1px solid #808080; border-radius: 6px;"
            )
        self.swatches["bg2"].setEnabled(self.gradient)
        pal = palette_from_spec(spec)
        self.preview.setStyleSheet(
            f"QFrame#themePreview {{ background: {pal['bg_css']}; border: 1px solid {pal['border']}; border-radius: 12px; }}"
        )
        bubble = "border-radius: 12px; padding: 6px 10px;"
        self.pv_assistant.setStyleSheet(
            f"background: {pal['assistant']}; color: {text_color_for(pal['assistant'])}; {bubble}")
        self.pv_user.setStyleSheet(
            f"background: {pal['user']}; color: {text_color_for(pal['user'])}; {bubble}")
        self.pv_input.setStyleSheet(
            f"background: {pal['input']}; color: {pal['muted']}; border: 1px solid {pal['accent']}; "
            f"border-radius: 12px; padding: 7px 12px;")

    def spec(self) -> dict:
        spec = dict(self.colors)
        spec["bg2"] = spec["bg2"] if self.gradient else None
        spec["name"] = self.name_edit.text().strip() or "Моя тема"
        return spec


def make_color_dialog(initial: QColor, parent) -> QColorDialog:
    dialog = QColorDialog(initial, parent)
    dialog.setWindowTitle("Колір повідомлень")
    dialog.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog, True)
    dialog.setStyleSheet(COLOR_DIALOG_STYLE)
    return dialog


class ChatStdout:
    """Підміна self.stdout у Command: усе виводиться в консоль, як раніше, і дублюється в чат."""

    def __init__(self, emit, console=None):
        self.emit = emit
        self.console = console

    def write(self, msg="", style_func=None, ending=None):
        if self.console is not None:
            try:
                self.console.write(msg, style_func, ending)
            except Exception:
                pass
        text = ANSI_RE.sub("", str(msg)).strip()
        if text and not text.startswith(CONSOLE_ONLY_PREFIXES):
            self.emit(text)

    def flush(self):
        if self.console is not None:
            try:
                self.console.flush()
            except Exception:
                pass

    def __getattr__(self, name):
        return getattr(self.console, name)


class Bridge(QObject):
    """Передає повідомлення з фонових потоків у GUI-потік."""
    assistant_message = pyqtSignal(str)
    user_message = pyqtSignal(str)


class Bubble(QWidget):
    def __init__(self, text: str, from_user: bool, color: str):
        super().__init__()
        self.from_user = from_user
        self.plain = text
        self.color = color
        self.label = QLabel()
        self.label.setTextFormat(Qt.TextFormat.RichText)
        self.label.setWordWrap(True)
        self.label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self.apply_color(color)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        if from_user:
            row.addStretch(1)
            row.addWidget(self.label)
        else:
            row.addWidget(self.label)
            row.addStretch(1)

    def apply_color(self, color: str):
        self.color = color
        corner = "border-bottom-right-radius: 4px;" if self.from_user else "border-bottom-left-radius: 4px;"
        self.label.setStyleSheet(
            f"background: {color}; color: {text_color_for(color)}; "
            f"border-radius: 14px; {corner} padding: 8px 12px;"
        )
        self.render_text()

    def render_text(self):
        self.label.setText(html.escape(self.plain).replace("\n", "<br>"))

    def limit_width(self, viewport_width: int):
        """Ширина бульбашки = ширина тексту, але не більше 70% чату."""
        self.ensurePolished()
        self.label.ensurePolished()
        pad = 24 + 2
        max_w = max(200, int(viewport_width * 0.7))
        rect = self.label.fontMetrics().boundingRect(
            0, 0, max_w - pad, 100000, Qt.TextFlag.TextWordWrap, self.plain
        )
        self.label.setFixedWidth(min(max_w, rect.width() + pad + 14))


class ChatView(QScrollArea):
    def __init__(self, settings: UiSettings):
        super().__init__()
        self.settings = settings
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setObjectName("chatContent")
        self.items = QVBoxLayout(content)
        self.items.setContentsMargins(16, 16, 16, 16)
        self.items.setSpacing(8)
        self.items.addStretch(1)
        self.setWidget(content)
        self.bubbles = []

    def add_message(self, text: str, from_user: bool):
        color = self.settings.effective_user_color if from_user else self.settings.effective_assistant_color
        bubble = Bubble(text, from_user, color)
        self.items.insertWidget(self.items.count() - 1, bubble)
        bubble.limit_width(self.viewport().width())
        self.bubbles.append(bubble)
        QTimer.singleShot(30, self.scroll_to_bottom)

    def restyle(self):
        for bubble in self.bubbles:
            bubble.limit_width(self.viewport().width())
            bubble.apply_color(
                self.settings.effective_user_color if bubble.from_user
                else self.settings.effective_assistant_color
            )

    def scroll_to_bottom(self):
        bar = self.verticalScrollBar()
        bar.setValue(bar.maximum())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        for bubble in self.bubbles:
            bubble.limit_width(self.viewport().width())


def separator(name: str, vertical: bool) -> QFrame:
    line = QFrame()
    line.setObjectName(name)
    if vertical:
        line.setFixedWidth(2)
    else:
        line.setFixedHeight(2)
    return line


class SettingsPage(QScrollArea):
    """Вкладка налаштувань: тема та кольори повідомлень."""

    def __init__(self, settings: UiSettings, on_change):
        super().__init__()
        self.settings = settings
        self.on_change = on_change
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        outer = QVBoxLayout(content)
        outer.setContentsMargins(32, 28, 32, 28)
        outer.setSpacing(14)

        title = QLabel("Налаштування")
        title.setObjectName("pageTitle")
        outer.addWidget(title)

        outer.addSpacing(6)
        outer.addWidget(self.section("Тема інтерфейсу"))
        self.theme_grid = QGridLayout()
        self.theme_grid.setHorizontalSpacing(12)
        self.theme_grid.setVerticalSpacing(12)
        self.theme_group = QButtonGroup(self)
        self.theme_group.setExclusive(True)
        self.theme_buttons = {}
        grid_wrap = QHBoxLayout()
        grid_wrap.addLayout(self.theme_grid)
        grid_wrap.addStretch(1)
        outer.addLayout(grid_wrap)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.add_btn = QPushButton("＋ Додати свою тему")
        self.edit_btn = QPushButton("Редагувати")
        self.delete_btn = QPushButton("Видалити")
        for btn in (self.add_btn, self.edit_btn, self.delete_btn):
            btn.setObjectName("flatBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            actions.addWidget(btn)
        actions.addStretch(1)
        outer.addLayout(actions)
        self.add_btn.clicked.connect(self.add_theme)
        self.edit_btn.clicked.connect(self.edit_theme)
        self.delete_btn.clicked.connect(self.delete_theme)

        outer.addSpacing(10)
        outer.addWidget(self.section("Колір повідомлень"))
        hint = QLabel("Окремо від теми. «Скинути» повертає колір теми.")
        hint.setObjectName("muted")
        outer.addWidget(hint)

        self.user_swatch = self.color_row(outer, "Ваші повідомлення", "user")
        self.assistant_swatch = self.color_row(outer, "Повідомлення асистента", "assistant")

        outer.addSpacing(6)
        preview = QFrame()
        preview.setObjectName("previewBox")
        pv = QVBoxLayout(preview)
        pv.setContentsMargins(16, 16, 16, 16)
        pv.setSpacing(8)
        self.preview_assistant = Bubble("Привіт! Так виглядають мої повідомлення", False, "#333")
        self.preview_user = Bubble("А так - ваші", True, "#333")
        pv.addWidget(self.preview_assistant)
        pv.addWidget(self.preview_user)
        outer.addWidget(preview)
        outer.addStretch(1)

        self.setWidget(content)
        self.refresh()

    def section(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    @staticmethod
    def theme_button_style(theme: dict) -> str:
        return (
            f"QPushButton {{ background: {theme['bg_css']}; color: {theme['text']}; "
            f"border: 2px solid {theme['border'] if not theme['border'].startswith('rgba') else '#6a58a8'}; "
            f"border-radius: 12px; font-size: 14px; font-weight: bold; }}"
            f"QPushButton:checked {{ border: 3px solid {theme['accent']}; }}"
            f"QPushButton:hover {{ border: 3px solid {theme['accent']}; }}"
        )

    def color_row(self, layout: QVBoxLayout, caption: str, kind: str) -> QPushButton:
        row = QHBoxLayout()
        row.setSpacing(10)
        label = QLabel(caption)
        label.setObjectName("rowLabel")
        label.setMinimumWidth(190)
        swatch = QPushButton()
        swatch.setFixedSize(56, 30)
        swatch.setCursor(Qt.CursorShape.PointingHandCursor)
        swatch.clicked.connect(lambda: self.pick_color(kind))
        reset = QPushButton("Скинути")
        reset.setObjectName("flatBtn")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(lambda: self.reset_color(kind))
        row.addWidget(label)
        row.addWidget(swatch)
        row.addWidget(reset)
        row.addStretch(1)
        layout.addLayout(row)
        return swatch

    def choose_theme(self, key: str):
        self.settings.theme = key
        self.settings.save()
        self.on_change()

    def pick_color(self, kind: str):
        current = (self.settings.effective_user_color if kind == "user"
                   else self.settings.effective_assistant_color)
        dialog = make_color_dialog(QColor(current), self)
        if not dialog.exec():
            return
        color = dialog.selectedColor()
        if not color.isValid():
            return
        setattr(self.settings, f"{kind}_color", color.name())
        self.settings.save()
        self.on_change()

    def reset_color(self, kind: str):
        setattr(self.settings, f"{kind}_color", None)
        self.settings.save()
        self.on_change()

    def rebuild_themes(self):
        """Перебудовує кнопки тем (вбудовані + власні)."""
        for btn in list(self.theme_buttons.values()):
            self.theme_group.removeButton(btn)
            self.theme_grid.removeWidget(btn)
            btn.setParent(None)
            btn.deleteLater()
        self.theme_buttons = {}
        columns = 4
        for index, (key, theme) in enumerate(self.settings.themes.items()):
            btn = QPushButton(theme["title"])
            btn.setCheckable(True)
            btn.setFixedSize(130, 76)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(self.theme_button_style(theme))
            btn.clicked.connect(lambda _=False, k=key: self.choose_theme(k))
            self.theme_group.addButton(btn)
            self.theme_buttons[key] = btn
            self.theme_grid.addWidget(btn, index // columns, index % columns)

    def add_theme(self):
        spec = self.settings.spec_of(self.settings.theme)
        spec["name"] = ""
        editor = ThemeEditor(spec, self, "Нова тема")
        if editor.exec():
            self.settings.theme = self.settings.add_custom(editor.spec())
            self.settings.save()
            self.on_change()

    def edit_theme(self):
        key = self.settings.theme
        if not self.settings.is_custom(key):
            return
        editor = ThemeEditor(self.settings.spec_of(key), self, "Редагування теми")
        if editor.exec():
            self.settings.custom_themes[key] = editor.spec()
            self.settings.save()
            self.on_change()

    def delete_theme(self):
        key = self.settings.theme
        if not self.settings.is_custom(key):
            return
        self.settings.delete_custom(key)
        self.settings.save()
        self.on_change()

    def refresh(self):
        """Оновлює стан елементів за поточними налаштуваннями."""
        signature = repr(list(self.settings.themes.items()))
        if signature != getattr(self, "_themes_signature", None):
            self.themes_signature = signature
            self.rebuild_themes()
        self.theme_buttons[self.settings.theme].setChecked(True)
        custom = self.settings.is_custom(self.settings.theme)
        self.edit_btn.setEnabled(custom)
        self.delete_btn.setEnabled(custom)
        user, assistant = self.settings.effective_user_color, self.settings.effective_assistant_color
        border = self.settings.palette["border"]
        border = "#6a58a8" if border.startswith("rgba") else border
        self.user_swatch.setStyleSheet(f"background: {user}; border: 1px solid {border}; border-radius: 8px;")
        self.assistant_swatch.setStyleSheet(f"background: {assistant}; border: 1px solid {border}; border-radius: 8px;")
        self.preview_user.apply_color(user)
        self.preview_assistant.apply_color(assistant)
        for bubble in (self.preview_assistant, self.preview_user):
            bubble.limit_width(600)


class MainWindow(QMainWindow):
    def __init__(self, runner: AssistantRunner, bridge: Bridge, settings: UiSettings = None):
        super().__init__()
        self.runner = runner
        self.settings = settings or UiSettings()
        self.setWindowTitle("Голосовий асистент")
        self.resize(1040, 660)
        self.setMinimumSize(700, 420)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(64)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(12, 16, 12, 16)
        side.setSpacing(10)

        self.home_btn = QPushButton()
        self.home_btn.setObjectName("sideBtn")
        self.home_btn.setToolTip("На головну")
        self.settings_btn = QPushButton()
        self.settings_btn.setObjectName("sideBtn")
        self.settings_btn.setToolTip("Налаштування")
        for btn in (self.home_btn, self.settings_btn):
            btn.setCheckable(True)
            btn.setIconSize(QSize(22, 22))
        side.addWidget(self.home_btn)
        side.addStretch(1)
        side.addWidget(self.settings_btn)
        nav = QButtonGroup(self)
        nav.setExclusive(True)
        for btn in (self.home_btn, self.settings_btn):
            nav.addButton(btn)
        self.home_btn.setChecked(True)

        self.chat = ChatView(self.settings)

        chat_page = QWidget()
        chat_layout = QVBoxLayout(chat_page)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)
        chat_layout.addWidget(self.chat, 1)
        chat_layout.addWidget(separator("hline", vertical=False))

        input_wrap = QWidget()
        input_layout = QHBoxLayout(input_wrap)
        input_layout.setContentsMargins(16, 12, 16, 12)
        self.input = QLineEdit()
        self.input.setPlaceholderText("Введіть команду або скажіть її голосом…")
        input_layout.addWidget(self.input)
        chat_layout.addWidget(input_wrap)

        self.settings_page = SettingsPage(self.settings, self.apply_theme)

        self.stack = QStackedWidget()
        self.stack.addWidget(chat_page)
        self.stack.addWidget(self.settings_page)

        self.controls = ControlPanel(is_running=lambda: self.runner.busy, started_at=lambda: self.runner.started_at)
        self.controls.setFixedWidth(84)
        self.controls.mic_clicked.connect(self.on_mic)
        self.controls.stop_clicked.connect(self.on_stop)

        outer.addWidget(sidebar)
        outer.addWidget(separator("vline", vertical=True))
        outer.addWidget(self.stack, 1)
        outer.addWidget(separator("vline", vertical=True))
        outer.addWidget(self.controls)

        self.input.returnPressed.connect(self.on_submit)
        self.home_btn.clicked.connect(self.show_chat)
        self.settings_btn.clicked.connect(self.show_settings)
        bridge.assistant_message.connect(self.show_assistant_message)
        bridge.user_message.connect(self.show_user_message)

        self.apply_theme()
        self.input.setFocus()

    def apply_theme(self):
        pal = self.settings.palette
        self.setStyleSheet(build_style(pal))
        self.home_btn.setIcon(make_icon("home", pal["icon"]))
        self.settings_btn.setIcon(make_icon("settings", pal["icon"]))
        self.controls.set_icons(make_icon("mic", pal["icon"]), make_icon("stop", "#d9534f"), pal["icon"],
                                make_icon("mic_off", "#d9534f"))
        self.chat.restyle()
        self.settings_page.refresh()

    def show_chat(self):
        self.stack.setCurrentIndex(0)
        self.home_btn.setChecked(True)
        self.input.setFocus()

    def show_settings(self):
        self.stack.setCurrentIndex(1)
        self.settings_btn.setChecked(True)

    @pyqtSlot(str)
    def show_assistant_message(self, text: str):
        self.chat.add_message(text, from_user=False)

    @pyqtSlot(str)
    def show_user_message(self, text: str):
        self.chat.add_message(text, from_user=True)

    def on_submit(self):
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        if self.runner.busy and is_stop_text(text):
            self.on_stop()
            return
        self.chat.add_message(text, from_user=True)
        self.runner.submit_text(text)

    def on_mic(self):
        """Вмикає/вимикає мікрофон. Текстове введення працює завжди."""
        self.runner.mic_on = not self.runner.mic_on
        self.controls.set_mic_state(self.runner.mic_on)

    def on_stop(self):
        self.runner.stop()


def is_stop_text(text: str) -> bool:
    from core.voice.text_post import is_stop_phrase
    return is_stop_phrase(text)


def run_gui(cmd):
    """Запускає інтерфейс і асистента (голос + текст). Викликається з Command.handle."""
    app = QApplication(sys.argv[:1])
    if sys.platform == "win32":
        app.setFont(QFont("Segoe UI", 10))

    bridge = Bridge()
    cmd.stdout = ChatStdout(bridge.assistant_message.emit, console=cmd.stdout)
    voice_engine.set_speak_listener(bridge.assistant_message.emit)

    runner = AssistantRunner(
        cmd,
        on_user=bridge.user_message.emit,
        on_assistant=bridge.assistant_message.emit,
    )
    window = MainWindow(runner, bridge)
    window.show()

    bridge.assistant_message.emit("Асистент запущений ...")
    runner.start()

    sys.exit(app.exec())
