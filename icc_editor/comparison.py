from PySide6 import QtWidgets as W
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter

from .effects import AXES, transform
from .patterns import PATTERNS, pattern
from .widgets import Slider, button, label, scroll


class Canvas(W.QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(180, 120)
        self.image = QImage()

    def paintEvent(self, e):
        with QPainter(self) as painter:
            painter.drawImage(self.rect(), self.image)


class Comparison(W.QMainWindow):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.canvas = Canvas()
        self.setCentralWidget(self.canvas)
        self.resize(800, 500)

    def closeEvent(self, e):
        self.owner.windows.discard(self)
        super().closeEvent(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.close()
        elif e.key() == Qt.Key_F11:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
        else:
            super().keyPressEvent(e)


class Patterns:
    def __init__(self, w):
        self.w = w
        self.windows = set()
        page = W.QVBoxLayout()
        page.addWidget(label("Visual comparison", True))
        self.choice = W.QComboBox()
        self.choice.setAccessibleName("Test pattern")
        self.choice.addItems(PATTERNS)
        page.addWidget(self.choice)
        self.canvas = Canvas()
        page.addWidget(self.canvas, 1)
        page.addWidget(button("Open another window", self.open))
        page.addWidget(
            label(
                "Move a window to each display. All windows follow this selection. F11 toggles full screen. Escape exits full screen or closes a window."
            )
        )
        page.addWidget(
            label(
                "Visual matching only. Patterns use RGB code values. Use live preview to see hardware ramp changes."
            )
        )
        w.tabs.insertTab(2, scroll(page), "Patterns")
        self.effects = {}
        self.axis = W.QComboBox()
        self.axis.addItems(("Global", *AXES))
        self.axis.setAccessibleName("Hue sector")
        self.axis.currentIndexChanged.connect(self.select_axis)
        advanced = W.QVBoxLayout()
        advanced.addWidget(label("Pattern preview only", True))
        advanced.addWidget(
            label(
                "Hue, saturation and six-axis edits affect app patterns only. Apply, Export ICC, live display ramps and presets exclude them."
            )
        )
        self.sample = Canvas()
        advanced.addWidget(self.sample)
        advanced.addWidget(self.axis)
        self.hue, self.saturation = W.QSpinBox(), W.QSpinBox()
        self.bars = {}
        for spin, name, lo, hi, initial, suffix in [
            (self.hue, "Hue", -180, 180, 0, "°"),
            (self.saturation, "Saturation", 0, 200, 100, " %"),
        ]:
            spin.setAccessibleName(name)
            spin.setRange(lo, hi)
            spin.setSuffix(suffix)
            spin.setValue(initial)
            bar = self.bars[name] = Slider(
                (lambda: w.increments["percent"].value())
                if name == "Saturation"
                else (lambda: 1)
            )
            if name == "Hue":
                bar.setToolTip("Click for 1°, Shift-click for 5°. Pattern only.")
            bar.setAccessibleName(name)
            bar.setRange(lo, hi)
            bar.setValue(initial)
            spin.valueChanged.connect(bar.setValue)
            bar.valueChanged.connect(spin.setValue)
            spin.valueChanged.connect(self.edit_effect)
            advanced.addWidget(label(name))
            advanced.addWidget(bar)
            advanced.addWidget(spin)
        advanced.addWidget(button("Reset preview effects", self.clear))
        advanced.addStretch()
        w.tabs.insertTab(3, scroll(advanced), "Advanced")
        self.choice.currentIndexChanged.connect(self.update)
        self.update()

    def select_axis(self):
        h, s = self.effects.get(self.axis.currentText(), (0, 100))
        self.selecting = True
        self.hue.setValue(h)
        self.saturation.setValue(s)
        self.selecting = False

    def edit_effect(self):
        if getattr(self, "selecting", False):
            return
        self.effects[self.axis.currentText()] = (
            self.hue.value(),
            self.saturation.value(),
        )
        self.update()

    def clear(self):
        self.effects.clear()
        self.select_axis()
        self.update()

    def open(self):
        view = Comparison(self)
        self.windows.add(view)
        self.update()
        view.show()

    def update(self):
        name = self.choice.currentText()
        pixels = transform(pattern(name), self.effects)
        sample = transform(pattern("Color patches"), self.effects)
        self.sample.image = QImage(sample.data, 6, 4, 18, QImage.Format_RGB888).copy()
        self.sample.update()
        if self.effects:
            name += " · Preview effects"
        h, width, _ = pixels.shape
        self.canvas.image = QImage(
            pixels.data, width, h, width * 3, QImage.Format_RGB888
        ).copy()
        self.canvas.update()
        for view in self.windows:
            view.setWindowTitle(name + " · F11 for full screen")
            view.canvas.image = self.canvas.image
            view.canvas.update()
