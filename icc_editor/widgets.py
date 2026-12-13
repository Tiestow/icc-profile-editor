import numpy as np
from PySide6 import QtWidgets as W
from PySide6.QtCore import QPointF, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF

from .curves import LIMITS


def label(text, heading=False):
    item = W.QLabel()
    item.setTextFormat(Qt.PlainText)
    item.setText(text)
    item.setWordWrap(True)
    item.setTextInteractionFlags(Qt.TextSelectableByMouse)
    if heading:
        item.setObjectName("heading")
    return item


def button(text, action):
    item = W.QPushButton(text)
    item.clicked.connect(lambda: action())
    return item


def row(*items):
    layout = W.QHBoxLayout()
    for item in items:
        layout.addWidget(item)
    return layout


def scroll(layout):
    box = W.QWidget()
    box.setLayout(layout)
    area = W.QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(box)
    area.setFrameShape(W.QFrame.NoFrame)
    return area


class Control(W.QWidget):
    edited = Signal(float)

    def __init__(self, key):
        super().__init__()
        lo, hi, default, step = LIMITS[key]
        temp = key == "temperature"
        if temp:
            lo -= step
        name = {
            "brightness": "Digital brightness",
            "lift": "Black lift",
            "gamma": "Global gamma",
        }.get(key, key.replace("_", " ").capitalize())
        spin = self.spin = W.QDoubleSpinBox()
        spin.setDecimals(0 if temp else 2 if step == 0.01 else 1)
        spin.setRange(lo, hi)
        spin.setSingleStep(step)
        spin.setSuffix(" K" if temp else "" if "gamma" in key else " %")
        spin.setKeyboardTracking(False)
        if temp:
            spin.setSpecialValueText("Unchanged")
        spin.setMinimumWidth(114)
        bar = self.slider = W.QSlider(Qt.Horizontal)
        bar.setRange(0, round((hi - lo) / step))
        bar.setAccessibleName(name)
        spin.setAccessibleName(name + " value")
        spin.setButtonSymbols(W.QAbstractSpinBox.NoButtons)
        self.lo, self.step = lo, step
        self.set(default)
        bar.valueChanged.connect(lambda n: spin.setValue(lo + n * step))
        spin.valueChanged.connect(
            lambda x: self.edited.emit((0 if x == lo else max(3000, x)) if temp else x)
        )
        reset = button("Reset", lambda: self.edited.emit(default))
        reset.setAccessibleName("Reset " + name)
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.addWidget(label(name))
        layout.addLayout(row(bar, spin, reset))

    def set(self, value):
        with QSignalBlocker(self.slider), QSignalBlocker(self.spin):
            self.spin.setValue(value)
            self.slider.setValue(round((value - self.lo) / self.step))


class Chart(W.QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(240, 185)
        self.setAccessibleName("RGB calibration curves")
        self.setMouseTracking(True)
        self.channels = [True] * 3
        self.mode = 0
        self.reference = False
        self.cursor_index = 0.5
        self.setFocusPolicy(Qt.StrongFocus)

    def mouseMoveEvent(self, e):
        self.cursor_index = max(
            0, min(1, (e.position().x() - 12) / (self.width() - 24))
        )
        self.update()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Left, Qt.Key_Right):
            self.cursor_index = max(
                0,
                min(
                    1, self.cursor_index + (1 if e.key() == Qt.Key_Right else -1) / 255
                ),
            )
            self.update()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.translate(12, 10)
            w, h = self.width() - 24, self.height() - 74
            fg = self.palette().windowText().color()
            p.setPen(self.palette().mid().color())
            for i in range(5):
                p.drawLine(0, i * h // 4, w, i * h // 4)
                p.drawLine(i * w // 4, 0, i * w // 4, h)
            p.setPen(QPen(fg, 1, Qt.DotLine))
            p.drawLine(0, h, w, 0)
            x = round(w * self.cursor_index)
            p.drawLine(x, 0, x, h)
            p.setPen(fg)
            p.drawText(0, h + 16, f"Input   {self.cursor_index:.3f}")
            for j, data in enumerate((self.original, self.modified)):
                if self.mode and self.mode != j + 1:
                    continue
                samples = [
                    np.interp(self.cursor_index, np.linspace(0, 1, len(c)), c)
                    for c in data
                ]
                p.setPen(fg)
                p.drawText(
                    0,
                    h + 33 + j * 16,
                    ("Ref     " if self.reference else "Base   ", "Edit     ")[j]
                    + "   ".join(f"{c} {v:.3f}" for c, v in zip("RGB", samples)),
                )
                for i, color in enumerate(("#DC5054", "#20A16B", "#4985EA")):
                    if not self.channels[i]:
                        continue
                    pen = QPen(QColor(color), 2 if j else 1.5)
                    pen.setDashPattern(([2, 7] if j else [1, 8]))
                    pen.setDashOffset(i * 3 + (1 if j else 0))
                    p.setPen(pen)
                    n = data.shape[1]
                    indices = np.linspace(0, n - 1, min(n, w * 2)).astype(int)
                    p.drawPolyline(
                        QPolygonF(
                            [
                                QPointF(w * k / (n - 1), h * (1 - data[i, k]))
                                for k in indices
                            ]
                        )
                    )
