import time

from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget


class DotsIndicator(QWidget):
    """Три крапки, що по черзі спалахують (простий індикатор «працюю»)."""

    def __init__(self, color: str = "#c9ccd3"):
        super().__init__()
        self.color = QColor(color)
        self.phase = 0
        self.setFixedSize(44, 16)
        self.timer = QTimer(self)
        self.timer.setInterval(180)
        self.timer.timeout.connect(self.step)

    def set_color(self, color: str):
        self.color = QColor(color)
        self.update()

    def step(self):
        self.phase = (self.phase + 1) % 3
        self.update()

    def start(self):
        self.phase = 0
        self.timer.start()

    def stop(self):
        self.timer.stop()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for i in range(3):
            color = QColor(self.color)
            color.setAlphaF(1.0 if i == self.phase else 0.3)
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(4 + i * 14, 4, 8, 8)
        p.end()


class ControlPanel(QFrame):
    """Мікрофон вмикається/вимикається; Stop видно лише поки команда виконується."""
    mic_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()

    def __init__(self, is_running, started_at):
        super().__init__()
        self.setObjectName("rightPanel")
        self.is_running = is_running
        self.started_at = started_at
        self.stopping = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)

        self.play_btn = QPushButton()
        self.play_btn.setObjectName("playBtn")
        self.play_btn.setToolTip("Мікрофон увімкнено (натисніть, щоб вимкнути)")
        self.play_btn.setIconSize(QSize(22, 22))
        self.play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_btn.clicked.connect(self.mic_clicked)

        self.stop_btn = QPushButton()
        self.stop_btn.setObjectName("stopBtn")
        self.stop_btn.setToolTip("Негайно зупинити команду (також можна сказати «стоп»)")
        self.stop_btn.setIconSize(QSize(20, 20))
        self.stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.stop_btn.clicked.connect(self.on_stop)
        self.stop_btn.hide()

        self.time_label = QLabel("0.0 с")
        self.time_label.setObjectName("timerLabel")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.hide()

        self.dots = DotsIndicator()
        self.dots.hide()

        layout.addWidget(self.play_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.stop_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(6)
        layout.addWidget(self.dots, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.time_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch(1)

        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.shown_running = False

    def set_icons(self, mic_on_icon, stop_icon, dots_color: str, mic_off_icon=None):
        self.mic_on_icon, self.mic_off_icon = mic_on_icon, mic_off_icon or mic_on_icon
        self.set_mic_state(getattr(self, "mic_on", True))
        self.stop_btn.setIcon(stop_icon)
        self.dots.set_color(dots_color)

    def set_mic_state(self, on: bool):
        self.mic_on = on
        self.play_btn.setIcon(self.mic_on_icon if on else self.mic_off_icon)
        self.play_btn.setStyleSheet("" if on else "border: 2px solid #d9534f;")
        self.play_btn.setToolTip("Мікрофон увімкнено (натисніть, щоб вимкнути)" if on
                                 else "Мікрофон вимкнено (натисніть, щоб увімкнути)")

    def on_stop(self):
        self.stopping = True
        self.stop_btn.setEnabled(False)
        self.time_label.setText("зупиняю…")
        self.stop_clicked.emit()

    def tick(self):
        running = bool(self.is_running())
        if running:
            if not self.shown_running:
                self.stopping = False
                self.stop_btn.setEnabled(True)
                self.stop_btn.show()
                self.dots.show()
                self.dots.start()
                self.time_label.show()
            if not self.stopping:
                self.time_label.setText(f"{max(0.0, time.time() - self.started_at()):.1f} с")
        elif self.shown_running:
            self.stop_btn.hide()
            self.dots.stop()
            self.dots.hide()
            self.time_label.hide()
            self.stopping = False
        self.shown_running = running
