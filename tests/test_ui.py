import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import pytest
from PySide6.QtWidgets import QApplication

from icc_editor.app import Window
from icc_editor.profile import Profile


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(tmp_path, app, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    # A modal error must fail headless CI instead of waiting for user input.
    unexpected = []

    def record_dialog(box):
        unexpected.append(box.text())
        return QMessageBox.Cancel

    monkeypatch.setattr(QMessageBox, "exec", record_dialog)
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda parent, title, message: unexpected.append(message),
    )
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    w = Window()
    w.show()
    app.processEvents()
    yield w
    w.confirm_discard = lambda: True
    w.close()
    assert not unexpected


def test_edit(window, tmp_path):
    w = window
    w.controls["blue_gain"].spin.setValue(85)
    assert w.chart.modified[2, -1] == 0.85
    w.undo.trigger()
    assert w.chart.modified[2, -1] == 1
    w.redo.trigger()
    assert w.chart.modified[2, -1] == 0.85
    p = tmp_path / "test.icc"
    w.write(p)
    w.open_file(p)
    assert w.chart.original[2, -1] == pytest.approx(0.85, abs=0.00001)
    assert "TRC" in w.info.toPlainText()
    w.flat.click()
    assert w.chart.modified[2, -1] == 1
    w.link.click()
    w.controls["green_gamma"].spin.setValue(1.2)
    assert w.values["red_gamma"] == 1.2
    assert Profile.open(p).base[0, -1] == 1


def test_displays(window, app, monkeypatch, tmp_path):
    from dataclasses import replace

    from PySide6.QtTest import QTest
    from test_preview import API, d, original

    from icc_editor.panel import Panel

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    api = API()
    other = replace(d, id="second", connector="DP-3")
    api.devices = [d, other]
    panel = Panel(window, api)

    def wait(condition):
        for i in range(150):
            if condition():
                return
            QTest.qWait(15)
        assert condition()

    wait(lambda: panel.monitors.count() == 3)
    panel.monitors.setCurrentIndex(2)
    assert window.monitor == other.key
    panel.monitors.setCurrentIndex(1)
    window.controls["blue_gain"].spin.setValue(85)
    panel.live.click()
    wait(lambda: api.ramps != original)
    assert api.ramps[2][-1] == 55705
    panel.deadline = 1
    wait(lambda: api.ramps == original)
    assert not panel.live.isChecked()
    panel.shutdown()


def test_patterns(window, app):
    p = window.patterns
    p.open()
    p.open()
    p.choice.setCurrentText("Grayscale")
    app.processEvents()
    assert len(p.windows) == 2
    for view in list(p.windows):
        assert view.canvas.image.width() == 256
        view.close()
    assert not p.windows


def test_isolated(window):
    before = window.generated()
    p = window.patterns
    p.choice.setCurrentText("Primaries and secondaries")
    p.axis.setCurrentText("Red")
    p.hue.setValue(120)
    assert p.canvas.image.pixelColor(0, 0).green() == 255
    assert window.generated() == before


def test_temperature_gap(window):
    control = window.controls["temperature"]
    control.spin.setValue(2951)
    assert window.values["temperature"] == 3000
    assert control.spin.value() == 3000


def test_accessibility(window, app):
    from PySide6.QtGui import QAccessible

    for theme in ("Light", "Dark"):
        window.scheme.setCurrentText(theme)
        for width, height in [(1280, 720), (1366, 768), (1920, 1080), (880, 640)]:
            window.resize(width, height)
            app.processEvents()
            assert window.width() <= width and window.height() <= height
    assert window.statusBar().currentMessage()
    assert window.tabs.count() == 5
    for c in window.controls.values():
        assert QAccessible.queryAccessibleInterface(c.spin).text(QAccessible.Name)
        assert QAccessible.queryAccessibleInterface(c.slider).text(QAccessible.Name)


def test_compare_reference(window, tmp_path):
    p = tmp_path / "reference.icm"
    window.edit_value("red_gain", 75)
    window.write(p)
    window.undo.trigger()
    before = window.generated()
    window.compare(Profile.open(p))
    assert window.chart.original[0, -1] == pytest.approx(0.75, abs=0.00001)
    assert window.generated() == before
    window.compare(None)
    assert window.chart.original[0, -1] == 1


def test_monitor_source_protection(window, tmp_path, monkeypatch):
    from dataclasses import replace

    from test_preview import API, d

    from icc_editor.panel import Panel
    from icc_editor.system import Entry

    f = tmp_path / "a.icc"
    window.write(f)
    left = replace(d, default_path="/a", profiles=(Entry("/a", "Default A", str(f)),))
    right = replace(
        d,
        id="right",
        connector="DP-3",
        default_path="/b",
        profiles=(Entry("/b", "B", str(f)),),
    )
    api = API()
    api.devices = [left, right]
    panel = Panel(window, api)
    panel.display(api.devices)
    panel.monitors.setCurrentIndex(1)
    panel.open_current.click()
    assert window.source_key == left.key
    window.edit_value("gamma", 1.3)
    panel.auto_load.setChecked(True)
    monkeypatch.setattr(window, "confirm_discard", lambda: False)
    panel.monitors.setCurrentIndex(2)
    assert window.values["gamma"] == 1.3
    assert panel.mismatch()
    monkeypatch.setattr(panel, "allow_source", lambda: False)
    panel.live.click()
    assert not panel.live.isChecked()
    panel.display([right, left])
    assert panel.device == right
    panel.display([left])
    assert panel.device is None
    panel.display([right, right])
    assert panel.device is None


def test_dirty_cancel(window, monkeypatch):
    from icc_editor.lcms import srgb

    window.name.setText("Another name")
    assert window.dirty()
    monkeypatch.setattr(window, "confirm_discard", lambda: False)
    window.load(Profile(srgb()))
    assert window.name.text() == "Another name"
    assert not window.close()


def test_shutdown_during_preview(window):
    from threading import Event

    from test_preview import API, d, original

    from icc_editor.panel import Panel

    api = API()
    panel = Panel(window, api)
    panel.display([d])
    panel.monitors.setCurrentIndex(1)
    panel.live.click()
    started = Event()

    def read(device):
        started.set()
        assert panel.cancelled.wait(2)
        return (3, 1), original

    api.gamma = read
    panel.submit(
        "preview",
        lambda: panel.preview.update(d, window.chart.modified, panel.cancelled.is_set),
    )
    assert started.wait(2)
    panel.shutdown()
    assert api.ramps == original
    assert not panel.preview.pending()


@pytest.mark.parametrize(
    "key,initial,expected",
    [
        ("brightness", 50, 51),
        ("gamma", 1, 1.05),
        ("temperature", 5000, 5250),
        ("blue_gamma", 1, 1.05),
    ],
)
def test_track_clicks(window, key, initial, expected, app):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    window.tabs.setCurrentIndex(int("_" in key))
    c = window.controls[key]
    c.spin.setValue(initial)
    app.processEvents()
    bar = c.slider
    assert bar.height() >= 24
    QTest.mouseClick(bar, Qt.LeftButton, Qt.NoModifier, QPoint(bar.width() - 3, 2))
    assert c.spin.value() == window.values[key] == expected
    QTest.mouseClick(
        bar, Qt.LeftButton, Qt.ControlModifier, QPoint(3, bar.height() - 2)
    )
    assert c.spin.value() == pytest.approx(expected - c.step)
    QTest.keyClick(bar, Qt.Key_Right)
    assert c.spin.value() == expected


def test_custom_track_and_drag(window, app):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    c = window.controls["contrast"]
    window.increments["percent"].setValue(2)
    bar = c.slider
    app.processEvents()
    QTest.mousePress(bar, Qt.LeftButton, Qt.NoModifier, QPoint(bar.width() // 2, 2))
    assert bar.isSliderDown()
    QTest.mouseMove(bar, QPoint(bar.width() - 1, 2))
    QTest.mouseRelease(bar, Qt.LeftButton, Qt.NoModifier, QPoint(bar.width() - 1, 2))
    assert c.spin.value() == 150
    QTest.mouseClick(bar, Qt.LeftButton, Qt.ShiftModifier, QPoint(2, 2))
    assert c.spin.value() == 140
    c.spin.setValue(102.3)
    assert window.values["contrast"] == 102.3


def test_advanced_track(window, app):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    window.tabs.setCurrentIndex(3)
    app.processEvents()
    bar = window.patterns.bars["Saturation"]
    window.increments["percent"].setValue(3)
    QTest.mouseClick(bar, Qt.LeftButton, Qt.NoModifier, QPoint(1, 1))
    assert window.patterns.saturation.value() == 97


def test_group_drag(window, app):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    window.tabs.setCurrentIndex(1)
    window.link.click()
    app.processEvents()
    bar = window.controls["green_gain"].slider
    QTest.mousePress(bar, Qt.LeftButton, Qt.NoModifier, QPoint(bar.width() - 5, 3))
    for x in (100, 70, 50):
        QTest.mouseMove(bar, QPoint(x, 3))
    QTest.mouseRelease(bar, Qt.LeftButton, Qt.NoModifier, QPoint(50, 3))
    assert len(window.history) == 1
    end = window.values
    assert end["red_gain"] == end["blue_gain"] < 100
    window.undo.trigger()
    assert not window.dirty()
    window.redo.trigger()
    assert window.values == end
    assert window.dirty()


def test_preferences(window, app):
    window.scheme.setCurrentText("Dark")
    window.side.hide()
    window.timeout.setValue(39)
    window.increments["gamma"].setValue(0.13)
    window.resize(720, 550)
    window.close()
    w = Window()
    w.show()
    app.processEvents()
    assert w.side.isHidden() and w.right.isVisible()
    assert w.scheme.currentText() == "Dark"
    assert w.timeout.value() == 39 and w.increments["gamma"].value() == 0.13
    assert w.width() == max(
        w.minimumWidth(), min(720, w.screen().availableGeometry().width())
    )
    assert not w.dirty()
    w.close()


@pytest.mark.parametrize(
    "data",
    [
        "{",
        '{"version":2,"timeout":42}',
        '{"version":1,"timeout":999,"sizes":[-1],"theme":[],"geometry":"bad"}',
    ],
)
def test_bad_preferences(window, data):
    from icc_editor.presets import home

    home("config").mkdir(parents=True, exist_ok=True)
    (home("config") / "settings.json").write_text(data)
    other = Window()
    assert other.timeout.value() == 20
    assert other.scheme.currentText() == "System"
    other.close()


def test_unsaved_choices(window, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QMessageBox

    window.edit_value("gamma", 1.3)
    choice = "Cancel"
    monkeypatch.setattr(QMessageBox, "exec", lambda self: None)
    monkeypatch.setattr(
        QMessageBox,
        "clickedButton",
        lambda self: next(b for b in self.buttons() if choice in b.text()),
    )
    assert not window.confirm_discard()
    choice = "Discard"
    assert window.confirm_discard()
    choice = "Export"
    monkeypatch.setattr(window, "save_file", lambda: None)
    assert not window.confirm_discard()
    window.write(tmp_path / "out.icc")
    assert not window.dirty()
    window.undo.trigger()
    assert window.dirty()
    window.redo.trigger()
    assert not window.dirty()


def test_preset_dirty_and_history(window, monkeypatch):
    from PySide6.QtWidgets import QInputDialog

    monkeypatch.setattr(QInputDialog, "getText", lambda *args: ("Test", True))
    window.edit_value("red_gain", 72)
    window.save_preset()
    assert not window.dirty()
    window.edit_value("red_gain", 81)
    window.load_preset()
    assert not window.dirty()
    window.undo.trigger()
    assert window.values["red_gain"] == 81
    window.redo.trigger()
    assert window.values["red_gain"] == 72
    window.name.setText("Different")
    assert window.dirty()


def test_panes(window, app):
    window.split.setSizes([280, 370, 350])
    window.remember_sizes()
    sizes = window.pane_sizes
    window.right.hide()
    window.close()
    w = Window()
    w.show()
    app.processEvents()
    assert w.pane_sizes == sizes
    assert w.side.isVisible() and w.right.isHidden()
    w.close()


@pytest.mark.parametrize("theme,color", [("Light", "#805500"), ("Dark", "#e5b567")])
def test_description_feedback(window, theme, color, app):
    from icc_editor.system import Entry

    window.scheme.setCurrentText(theme)
    window.name.setText("  OFFICE   White ")
    app.processEvents()
    before = window.tabs.geometry()
    filename = "icc-editor-" + "a" * 64 + ".icc"
    path = "/elsewhere/" + filename
    window.set_catalog(
        [Entry("/other", "Office display", path), Entry("/other", "Office white", path)]
    )
    app.processEvents()
    assert window.tabs.geometry() == before
    assert window.name_warning.isVisible()
    assert window.name_warning.palette().windowText().color().name() == color
    assert (
        window.name_warning.text()
        == "A profile with this description already exists. Choose a unique description."
    )
    for widget in (window.name, window.name_warning):
        assert "Office display" in widget.toolTip()
        assert filename in widget.toolTip()
        assert "/elsewhere" not in widget.toolTip()
    assert window.name.property("duplicate")
    window.name.setFocus()
    image = window.name.grab().toImage()
    assert image.pixelColor(1, image.height() // 2).name() == color
    assert window.generated()
    window.name.setText("Office white 2")
    app.processEvents()
    assert window.tabs.geometry() == before
    assert not window.name.toolTip() and not window.name_warning.toolTip()
    assert not window.name.accessibleDescription()
    assert window.name_warning.isHidden() and not window.name.property("duplicate")
    window.name.setText("Office white")
    assert window.name_warning.isVisible()
    window.set_catalog([])
    assert window.name_warning.isHidden() and window.generated()


def test_catalog_offline(window, tmp_path):
    from test_preview import API

    from icc_editor.panel import Panel

    api = API()

    def unavailable():
        raise RuntimeError("colord unavailable")

    api.descriptions = unavailable
    panel = Panel(window, api)
    panel.tasks[-1][1].exception(timeout=2)
    panel.tick()
    window.name.setText("Offline")
    window.write(tmp_path / "offline.icc")
    assert window.name_warning.isHidden()
    assert Profile.open(tmp_path / "offline.icc").name == "Offline"


@pytest.mark.parametrize("include", [True, False])
def test_export_privacy(window, tmp_path, monkeypatch, include):
    import json

    from PySide6 import QtWidgets as W

    from icc_editor.presets import preset

    p = preset("Example", {}, "private")
    monkeypatch.setattr(window, "selected", lambda: p)

    def accept(box):
        assert not box.checkBox().isChecked()
        box.checkBox().setChecked(include)
        return W.QMessageBox.Ok

    monkeypatch.setattr(W.QMessageBox, "exec", accept)
    path = tmp_path / "preset.json"
    monkeypatch.setattr(
        W.QFileDialog, "getSaveFileName", lambda *a, **kw: (str(path), "")
    )
    window.export_json()
    assert json.loads(path.read_text())["monitor"] == ("private" if include else "")
    assert p["monitor"] == "private"


@pytest.mark.parametrize(
    "choice", ["Keep changes", "Revert", "escape", "close", "timeout"]
)
def test_decision_dialog(window, choice, app):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from test_preview import API, d

    from icc_editor.panel import Decision, Panel

    panel = Panel(window, API())
    r = Decision(d, 20, None)
    panel.show_prompt(r)
    box = panel.dialog
    if choice == "escape":
        QTest.keyClick(box, Qt.Key_Escape)
    elif choice == "close":
        box.close()
    elif choice == "timeout":
        r.deadline = 0
        assert not r.wait(lambda: False)
        QTest.qWait(170)
    else:
        next(b for b in box.buttons() if b.text() == choice).click()
    app.processEvents()
    assert r.done.is_set() and r.accepted == (choice == "Keep changes")
    assert panel.dialog is None


def test_set_default_revert_under_lock(window, tmp_path, monkeypatch, app):
    from dataclasses import replace
    from time import monotonic

    from PySide6 import QtWidgets as W
    from PySide6.QtTest import QTest
    from test_system import Fake, left

    from icc_editor.lcms import srgb
    from icc_editor.panel import Panel
    from icc_editor.preview import Preview

    api = Fake()
    profiles = []
    for entry in left.profiles:
        path = tmp_path / entry.name
        path.write_bytes(srgb())
        profiles.append(replace(entry, file=str(path)))
    api.devices[0] = replace(left, profiles=tuple(profiles))
    panel = Panel(window, api)

    def wait(fn):
        end = monotonic() + 3
        while not fn() and monotonic() < end:
            QTest.qWait(20)
        assert fn()

    wait(lambda: panel.monitors.count() > 1)
    panel.monitors.setCurrentIndex(1)
    panel.entries.setCurrentIndex(1)
    monkeypatch.setattr(W.QMessageBox, "exec", lambda self: W.QMessageBox.Yes)
    panel.default.click()
    wait(lambda: panel.dialog is not None)
    with pytest.raises(RuntimeError, match="Another"):
        Preview(api).acquire()
    panel.dialog.close()
    wait(lambda: not panel.busy)
    assert api.devices[0].default == profiles[0] and len(api.calls) == 2
    assert not panel.activation.path.exists()
