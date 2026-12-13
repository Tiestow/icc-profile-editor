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
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    w = Window()
    w.show()
    app.processEvents()
    yield w
    w.close()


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
