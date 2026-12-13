import json
import sys
from html import escape
from pathlib import Path

from PySide6 import QtWidgets as W
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon

from . import preferences
from .curves import DEFAULTS, RGB, adjust, diagnostics, linear
from .inspection import report
from .lcms import srgb
from .presets import Library, checked, preset, read_json, xdg
from .profile import Profile
from .theme import theme
from .widgets import Chart, Control, button, label, row, scroll
from .writer import export, render

FILTER = "Display profiles (*.icc *.icm *.ICC *.ICM)"


class Window(W.QMainWindow):
    def __init__(self):
        super().__init__()
        self.resize(1200, 690)
        self.setWindowIcon(
            QIcon(str(Path(__file__).with_name("icc-profile-editor.svg")))
        )
        self.statusBar().showMessage("Offline editing")
        self.statusBar().setMinimumHeight(24)
        self.monitor = ""
        self.source_key = ""
        self.saved = None
        self.drag_start = None
        self.panel = None
        self.history = []
        self.future = []
        self.library = None
        self.toolbar = self.addToolBar("Profile")
        self.toolbar.setMovable(False)
        file = self.menuBar().addMenu("&File")
        edit = self.menuBar().addMenu("&Edit")
        presets = self.menuBar().addMenu("&Presets")
        view = self.menuBar().addMenu("&View")

        def command(menu, text, key, fn, visible=True):
            action = menu.addAction(text)
            if key:
                action.setShortcut(key)
            action.triggered.connect(lambda: self.attempt(fn))
            if visible:
                self.toolbar.addAction(action)
            return action

        command(file, "New sRGB", "Ctrl+N", lambda: self.load(Profile(srgb())))
        command(file, "Open…", "Ctrl+O", self.choose)
        command(file, "Compare file…", "Ctrl+Shift+O", self.choose_reference)
        command(file, "Export ICC…", "Ctrl+Shift+S", self.save_file).setToolTip(
            "Write a new ICC with edited calibration. Leaves display settings unchanged."
        )
        self.toolbar.addSeparator()
        self.undo = command(
            edit, "Undo", "Ctrl+Z", lambda: self.travel(self.history, self.future)
        )
        self.redo = command(
            edit, "Redo", "Ctrl+Shift+Z", lambda: self.travel(self.future, self.history)
        )
        command(edit, "Reset all", "Ctrl+R", lambda: self.change(DEFAULTS, False))
        command(file, "Quit", "Ctrl+Q", self.close, False)
        self.split = W.QSplitter()
        self.setCentralWidget(self.split)
        self.side = W.QScrollArea()
        self.side_content = W.QWidget()
        self.side_content.setObjectName("sidebar")
        self.side_content.setMinimumWidth(180)
        command(
            view,
            "Toggle sidebar",
            "Ctrl+B",
            lambda: self.side.setVisible(not self.side.isVisible()),
            False,
        )
        self.sidebar = W.QVBoxLayout(self.side_content)
        self.sidebar.addWidget(label("Saved presets", True))
        self.list = W.QListWidget()
        self.list.setAccessibleName("Saved presets")
        self.list.itemActivated.connect(lambda: self.attempt(self.load_preset))
        self.sidebar.addWidget(self.list)
        save_preset = button("Save preset…", lambda: self.attempt(self.save_preset))
        save_preset.setToolTip(
            "Save adjustments and linear bypass for reuse. The source ICC and display stay unchanged."
        )
        self.sidebar.addLayout(
            row(
                save_preset,
                button("Load", lambda: self.attempt(self.load_preset)),
            )
        )
        for text, fn in [
            ("Rename…", lambda: self.copy_preset(True)),
            ("Duplicate…", self.copy_preset),
            ("Delete…", self.delete_preset),
            ("Import JSON…", self.import_json),
            ("Export JSON…", self.export_json),
        ]:
            command(presets, text, None, fn, False)
        self.side.setWidgetResizable(True)
        self.side.setFrameShape(W.QFrame.NoFrame)
        self.side.setWidget(self.side_content)
        self.side.setMinimumWidth(180)
        self.list.setMinimumHeight(64)
        self.split.addWidget(self.side)
        activity = W.QToolBar("Panels", self)
        activity.setMovable(False)
        activity.setIconSize(QSize(18, 18))
        activity.setFixedWidth(44)
        self.addToolBar(Qt.LeftToolBarArea, activity)
        for text, icon, fn in [
            (
                "Toggle monitors and presets",
                W.QStyle.SP_ComputerIcon,
                lambda: self.side.setVisible(not self.side.isVisible()),
            ),
            (
                "Toggle inspector",
                W.QStyle.SP_FileDialogDetailedView,
                lambda: self.right.setVisible(not self.right.isVisible()),
            ),
            (
                "Settings",
                W.QStyle.SP_FileDialogContentsView,
                lambda: self.tabs.setCurrentIndex(self.tabs.count() - 1),
            ),
        ]:
            action = activity.addAction(self.style().standardIcon(icon), text)
            action.setToolTip(text)
            action.triggered.connect(fn)
        center = W.QWidget()
        layout = W.QVBoxLayout(center)
        self.source = label("")
        layout.addWidget(self.source)
        layout.addWidget(label("Export description", True))
        self.name = W.QLineEdit()
        self.name.setAccessibleName("Export description")
        self.name.setMaxLength(200)
        layout.addWidget(self.name)
        self.catalog = {}
        self.name_warning = label(
            "A profile with this description already exists. Choose a unique description."
        )
        policy = self.name_warning.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.name_warning.setSizePolicy(policy)
        self.name_warning.setObjectName("warning")
        self.name_warning.hide()
        layout.addWidget(self.name_warning)
        self.name.textChanged.connect(self.validate_description)
        self.tabs = W.QTabWidget()
        layout.addWidget(self.tabs)
        self.increments = {}
        for key, step, default, maximum, suffix in [
            ("percent", 0.1, 1, 20, " %"),
            ("gamma", 0.01, 0.05, 0.5, ""),
            ("temperature", 50, 250, 2000, " K"),
        ]:
            spin = W.QDoubleSpinBox()
            spin.setDecimals(0 if step == 50 else 2 if step == 0.01 else 1)
            spin.setRange(step, maximum)
            spin.setSingleStep(step)
            spin.setSuffix(suffix)
            spin.setAccessibleName(key.capitalize() + " click increment")
            spin.setValue(default)
            self.increments[key] = spin
        self.controls = {}
        self.link = W.QCheckBox("Link RGB channels")
        self.link.setToolTip(
            "Set all three gains or all three gammas to the next edited value. Uncheck to adjust separately."
        )
        for rgb in (False, True):
            page = W.QVBoxLayout()
            if rgb:
                page.addWidget(self.link)
            else:
                page.addWidget(label("Match two monitors", True))
                page.addWidget(
                    label(
                        "Select the target and open its current profile. Show the same pattern on both displays, then enable Live preview. Match whites in RGB, midtones with gamma and shadows with Black lift. Export ICC or Apply when ready."
                    )
                )
            for key in DEFAULTS:
                if ("_" in key) != rgb:
                    continue
                control = Control(key, self.increments)
                control.slider.sliderPressed.connect(self.begin_drag)
                control.slider.sliderReleased.connect(self.end_drag)
                control.edited.connect(lambda x, k=key: self.edit_value(k, x))
                self.controls[key] = control
                page.addWidget(control)
            if not rgb:
                page.addWidget(
                    label(
                        "Visual matching adjusts calibration curves. An instrument is needed to measure color accuracy. The ICC color-space description stays intact."
                    )
                )
            page.addStretch()
            self.tabs.addTab(scroll(page), "RGB" if rgb else "Basic")
        self.flat = W.QCheckBox("Replace source calibration with linear ramps")
        self.flat.setToolTip(
            "Start from straight ramps instead of the original calibration. Uncheck to apply your edits over the original curves."
        )
        self.flat.clicked.connect(lambda on: self.change(self.values, on))
        layout.addWidget(self.flat)
        self.settings = W.QVBoxLayout()
        self.scheme = W.QComboBox()
        self.scheme.addItems(["System", "Light", "Dark"])
        self.scheme.setAccessibleName("Theme")
        self.settings.addLayout(row(label("Theme"), self.scheme))
        self.timeout = W.QSpinBox()
        self.timeout.setRange(10, 60)
        self.timeout.setValue(20)
        self.timeout.setSuffix(" s")
        self.timeout.setAccessibleName("Preview and confirmation timeout")
        self.settings.addLayout(
            row(label("Preview and confirmation timeout"), self.timeout)
        )
        self.settings.addWidget(label("Slider click increments", True))
        for key, spin in self.increments.items():
            self.settings.addLayout(row(label(key.capitalize()), spin))
        self.settings.addWidget(
            label(
                "Ctrl-click for one fine step. Shift-click for five normal steps. Temperature clicks round to 50 K."
            )
        )
        self.scheme.currentTextChanged.connect(lambda m: theme(self, m))
        W.QApplication.styleHints().colorSchemeChanged.connect(self.follow_system)
        self.device_info = W.QPlainTextEdit()
        self.device_info.setReadOnly(True)
        self.settings.addWidget(label("Monitor information", True))
        self.settings.addWidget(self.device_info)
        self.settings.addStretch()
        self.tabs.addTab(scroll(self.settings), "Settings")
        from .comparison import Patterns

        self.patterns = Patterns(self)
        self.split.addWidget(center)
        self.right = W.QTabWidget()
        self.chart = Chart()
        curves = W.QVBoxLayout()
        self.mode = W.QComboBox()
        self.mode.addItems(["Compare", "Original", "Modified"])
        self.mode.setAccessibleName("Curve comparison")
        self.mode.currentIndexChanged.connect(self.show_curves)
        channels = row(self.mode)
        for i, c in enumerate(RGB):
            check = W.QCheckBox(c.capitalize())
            check.setChecked(True)
            check.toggled.connect(lambda on, n=i: self.toggle_channel(n, on))
            channels.addWidget(check)
        curves.addLayout(channels)
        self.reference = label("")
        self.clear_reference = button("Use source", lambda: self.compare(None))
        curves.addLayout(row(self.reference, self.clear_reference))
        curves.addWidget(self.chart, 1)
        curves.addWidget(
            label(
                "Dotted diagonal · linear   Short marks · original or reference   Long marks · modified\nMove the pointer or use ← and → to inspect values."
            )
        )
        self.warning = label("")
        self.warning.setToolTip(
            "Clipping merges several inputs into black or white. Levels estimate distinct 8-bit outputs from 256 inputs per channel. Fewer levels can cause banding."
        )
        self.warning.setObjectName("warning")
        curves.addWidget(self.warning)
        self.summary = label("")
        curves.addWidget(self.summary)
        self.right.addTab(scroll(curves), "Calibration curves")
        self.info = W.QPlainTextEdit()
        self.info.setReadOnly(True)
        self.info.setAccessibleName("Profile details")
        self.right.addTab(self.info, "Profile information")
        self.split.addWidget(self.right)
        self.split.setChildrenCollapsible(False)
        self.pane_sizes = [248, 490, 420]
        self.split.setSizes(self.pane_sizes)
        self.split.splitterMoved.connect(self.remember_sizes)
        preferences.restore(self)
        self.name.textChanged.connect(self.mark_dirty)
        self.follow_system()
        self.load(Profile(srgb()))
        self.attempt(self.refresh_library)

    def remember_sizes(self):
        self.pane_sizes = [
            size or prior for size, prior in zip(self.split.sizes(), self.pane_sizes)
        ]

    def follow_system(self):
        theme(self, self.scheme.currentText())

    def attempt(self, fn):
        try:
            return fn()
        except (ValueError, OSError, RuntimeError) as e:
            box = W.QMessageBox(self)
            box.setWindowTitle("Unable to complete action")
            box.setTextFormat(Qt.PlainText)
            if isinstance(e, OSError):
                box.setText(
                    e.strerror
                    or "File operation failed. Check permissions and available space."
                )
            else:
                box.setText(str(e))
            if e.__cause__:
                box.setDetailedText(
                    type(e.__cause__).__name__ + " · " + str(e.__cause__)
                )
            box.exec()

    def snapshot(self):
        return self.values, self.reset, self.name.text()

    def dirty(self):
        return self.saved is not None and self.saved != self.snapshot()

    @staticmethod
    def description_key(text):
        return " ".join(text.split()).casefold()

    def set_catalog(self, entries):
        # Registered titles precede embedded description aliases in the catalog.
        profiles = {}
        self.catalog = {}
        for entry in entries:
            profile = profiles.setdefault(entry.path, entry)
            self.catalog[self.description_key(entry.name)] = profile
        self.validate_description()

    def validate_description(self):
        key = self.description_key(self.name.text())
        conflict = self.catalog.get(key) if key else None
        tooltip = ""
        if conflict:
            filename = Path(conflict.file).name
            tooltip = "<qt>" + escape(conflict.name)
            if filename:
                tooltip += "<br>" + escape(filename)
            tooltip += "</qt>"
        self.name.setToolTip(tooltip)
        self.name_warning.setToolTip(tooltip)
        self.name_warning.setVisible(bool(conflict))
        self.name.setAccessibleDescription(self.name_warning.text() if conflict else "")
        if self.name.property("duplicate") != bool(conflict):
            self.name.setProperty("duplicate", bool(conflict))
            self.name.style().unpolish(self.name)
            self.name.style().polish(self.name)
            self.name.update()

    def mark_dirty(self):
        self.setWindowModified(self.dirty())

    def confirm_discard(self):
        if not self.dirty():
            return True
        box = W.QMessageBox(self)
        box.setWindowTitle("Unsaved changes")
        box.setText("Keep your edits before leaving this document?")
        box.setInformativeText(
            "Export ICC saves the resulting profile. A preset saves only adjustments and linear bypass. Apply changes the display separately."
        )
        export_button = box.addButton("Export ICC…", W.QMessageBox.AcceptRole)
        preset_button = box.addButton("Save preset…", W.QMessageBox.ActionRole)
        discard = box.addButton(W.QMessageBox.Discard)
        box.setDefaultButton(box.addButton(W.QMessageBox.Cancel))
        box.exec()
        choice = box.clickedButton()
        if choice == export_button:
            return bool(self.attempt(self.save_file))
        if choice == preset_button:
            return bool(self.attempt(self.save_preset))
        return choice == discard

    def closeEvent(self, event):
        if not self.confirm_discard():
            event.ignore()
            return
        for view in list(self.patterns.windows):
            view.close()
        if self.panel:
            self.panel.shutdown()
        try:
            preferences.save(self)
        except OSError:
            W.QMessageBox.warning(
                self,
                "Settings unavailable",
                "Could not save preferences. Check access to your XDG config directory.",
            )
        super().closeEvent(event)

    def load(self, p, source_key=""):
        if not self.confirm_discard():
            return
        self.drag_start = None
        self.saved = None
        self.source_key = source_key
        self.source.setText(
            "Source   "
            + p.name[:75]
            + (" · " + p.path.name[:55] if p.path else " · Generic")
        )
        self.source.setToolTip(p.name)
        if self.panel and self.panel.live.isChecked():
            self.panel.stop()
        self.profile = p
        self.name.setText(
            p.name[:176] + " · Edited" if p.data[8] == 4 else p.name[:176] + " - Edited"
        )
        self.setWindowTitle(p.name[:90] + "[*] — ICC Profile Editor")
        self.info.setPlainText(report(p))
        self.summary.setText(
            f"{p.name[:90]}\nICC v{p.data[8]}   ·   RGB display   ·   "
            + ("Source VCGT" if b"vcgt" in p.tags else "Linear baseline")
        )
        self.history.clear()
        self.future.clear()
        self.compare(None)
        self.restore((DEFAULTS, False))
        self.saved = self.snapshot()
        self.mark_dirty()
        if self.panel:
            self.panel.refresh_controls()

    def choose_reference(self):
        path = W.QFileDialog.getOpenFileName(
            self, "Compare calibration curves", "", FILTER
        )[0]
        if path:
            self.compare(Profile.open(path))

    def compare(self, p):
        self.chart.original = (p or self.profile).base
        self.mode.setItemText(1, "Reference" if p else "Original")
        self.chart.reference = bool(p)
        self.reference.setText("Reference   " + p.name[:70] if p else "")
        self.reference.setVisible(bool(p))
        self.clear_reference.setVisible(bool(p))
        if p:
            self.mode.setCurrentIndex(0)
            self.right.show()
            self.right.setCurrentIndex(0)
        self.chart.update()

    def choose(self):
        path = W.QFileDialog.getOpenFileName(self, "Open profile", "", FILTER)[0]
        if path:
            self.open_file(path)

    def open_file(self, path, source_key=""):
        self.load(Profile.open(path), source_key)

    def generated(self):
        return render(self.profile, self.name.text(), self.values, self.reset)

    def write(self, path):
        export(path, self.generated())
        self.saved = self.snapshot()
        self.mark_dirty()

    def save_file(self):
        path = W.QFileDialog.getSaveFileName(
            self,
            "Export to a new file",
            "edited.icc",
            FILTER,
            options=W.QFileDialog.DontConfirmOverwrite,
        )[0]
        if path:
            self.write(path)
            self.statusBar().showMessage("Exported " + Path(path).name, 5000)
            return True

    def edit_value(self, key, value):
        keys = [key]
        if self.link.isChecked() and "_" in key:
            keys = [c + "_" + key.split("_")[1] for c in RGB]
        self.change(self.values | dict.fromkeys(keys, value), self.reset)
        self.controls[key].set(value)

    def begin_drag(self):
        self.drag_start = (self.values, self.reset)

    def end_drag(self):
        start, self.drag_start = self.drag_start, None
        if start is not None and start != (self.values, self.reset):
            self.record_edit(start)
        self.history_actions()

    def history_actions(self):
        self.undo.setEnabled(bool(self.history) and self.drag_start is None)
        self.redo.setEnabled(bool(self.future) and self.drag_start is None)

    def record_edit(self, state):
        self.history.append(state)
        self.history = self.history[-500:]
        self.future.clear()

    def travel(self, source, dest):
        dest.append((self.values, self.reset))
        self.restore(source.pop())

    def change(self, values, reset):
        if (values, reset) == (self.values, self.reset):
            return
        if self.drag_start is None:
            self.record_edit((self.values, self.reset))
        self.restore((values, reset))

    def restore(self, state):
        self.values, self.reset = state
        self.flat.setChecked(self.reset)
        for key, c in self.controls.items():
            c.set(self.values[key])
        self.history_actions()
        self.mark_dirty()
        base = self.profile.base
        self.chart.modified = adjust(
            linear(base.shape[1]) if self.reset else base, self.values
        )
        self.warning.setText(diagnostics(self.chart.modified))
        if self.panel:
            self.panel.changed()
        self.chart.update()

    def show_curves(self, mode):
        self.chart.mode = mode
        self.chart.update()

    def toggle_channel(self, i, on):
        self.chart.channels[i] = on
        self.chart.update()

    def refresh_library(self, select=""):
        self.library = Library()
        self.list.clear()
        for name, p in self.library.items.items():
            item = W.QListWidgetItem(name)
            item.setToolTip(
                "Monitor-specific preset" if p["monitor"] else "All displays"
            )
            self.list.addItem(item)
            if name == select:
                self.list.setCurrentItem(item)

    def selected(self):
        if not self.list.currentItem():
            raise ValueError("Select a saved preset first")
        return self.library.items[self.list.currentItem().text()]

    def store(self, p, previous=None):
        (self.library or Library()).save(p, previous)
        self.refresh_library(p["name"])

    def save_preset(self):
        name, ok = W.QInputDialog.getText(self, "Save preset", "Name")
        if ok:
            self.store(preset(name, self.values, self.monitor, self.reset))
            self.saved = self.values, self.reset, self.saved[2]
            self.mark_dirty()
            return True

    def load_preset(self):
        p = self.selected()
        if (
            p["monitor"]
            and p["monitor"] != self.monitor
            and W.QMessageBox.question(
                self, "Different monitor", "Load settings from another monitor?"
            )
            != W.QMessageBox.Yes
        ):
            return
        self.change(p["values"], p["linear"])

    def copy_preset(self, rename=False):
        p = self.selected()
        name, ok = W.QInputDialog.getText(
            self, "Rename" if rename else "Duplicate", "New name"
        )
        if ok:
            self.store(p | {"name": name}, p["name"] if rename else None)

    def delete_preset(self):
        p = self.selected()
        if (
            W.QMessageBox.question(
                self,
                "Delete preset",
                "Delete the selected preset?",
                W.QMessageBox.Yes | W.QMessageBox.No,
                W.QMessageBox.No,
            )
            == W.QMessageBox.Yes
        ):
            self.library.delete(p["name"])
            self.refresh_library()

    def import_json(self):
        path = W.QFileDialog.getOpenFileName(
            self, "Import preset", "", "JSON (*.json)"
        )[0]
        if path:
            self.store(checked(read_json(Path(path))))

    def export_json(self):
        p = self.selected()
        include = W.QCheckBox(
            "Include monitor association (device ID, serial, connector and EDID hash)"
        )
        if p["monitor"]:
            box = W.QMessageBox(self)
            box.setWindowTitle("Export preset")
            box.setText("Monitor identifiers are private. Omit them when sharing.")
            box.setCheckBox(include)
            box.setStandardButtons(W.QMessageBox.Ok | W.QMessageBox.Cancel)
            if box.exec() != W.QMessageBox.Ok:
                return
        path = W.QFileDialog.getSaveFileName(
            self,
            "Export preset",
            "preset.json",
            "JSON (*.json)",
            options=W.QFileDialog.DontConfirmOverwrite,
        )[0]
        if path:
            with open(path, "x") as f:
                json.dump(
                    p if include.isChecked() else p | {"monitor": ""}, f, indent=2
                )


def main():
    if (xdg() / "applications" / "icc-profile-editor.desktop").is_file():
        W.QApplication.setDesktopFileName("icc-profile-editor")
    app = W.QApplication(sys.argv)
    app.setApplicationName("ICC Profile Editor")
    w = Window()
    from .bus import Bus
    from .panel import Panel

    panel = Panel(w, Bus())
    app.aboutToQuit.connect(panel.shutdown)
    w.show()
    if len(sys.argv) > 1:
        w.attempt(lambda: w.open_file(sys.argv[1]))
    return app.exec()
