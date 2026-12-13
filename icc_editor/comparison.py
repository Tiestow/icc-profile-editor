from PySide6 import QtWidgets as W
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter

from .patterns import PATTERNS, pattern
from .widgets import button, label, scroll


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
        self.choice.currentIndexChanged.connect(self.update)
        self.update()

    def open(self):
        view = Comparison(self)
        self.windows.add(view)
        self.update()
        view.show()

    def update(self):
        name = self.choice.currentText()
        pixels = pattern(name)
        h, width, _ = pixels.shape
        self.canvas.image = QImage(
            pixels.data, width, h, width * 3, QImage.Format_RGB888
        ).copy()
        self.canvas.update()
        for view in self.windows:
            view.setWindowTitle(name + " · F11 for full screen")
            view.canvas.image = self.canvas.image
            view.canvas.update()
