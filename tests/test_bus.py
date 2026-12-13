from types import SimpleNamespace

import pytest

from icc_editor.bus import Bus


def test_clones_never_get_gamma(monkeypatch):
    bus = Bus()
    d = SimpleNamespace(model="LCD", connector="DP-2", serial="3")
    output = [
        0,
        1,
        2,
        [],
        "DP-2",
        {"product": SimpleNamespace(value="LCD"), "serial": SimpleNamespace(value="3")},
    ]
    monkeypatch.setattr(bus, "mutter", lambda method: [3, [], [output, output]])
    with pytest.raises(RuntimeError, match="unique"):
        bus.gamma(d)


def test_gamma_arguments(monkeypatch):
    bus = Bus()
    calls = []
    monkeypatch.setattr(bus, "mutter", lambda *args: calls.append(args))
    rgb = [[0, 1], [0, 2], [0, 3]]
    bus.set_gamma((6, 7), rgb)
    assert calls == [("SetCrtcGamma", "uuaqaqaq", 6, 7, *rgb)]


def test_configuration_changed(monkeypatch):
    bus = Bus()
    monkeypatch.setattr(bus, "call", lambda *args: [["/display"]])
    properties = {
        "DeviceId": "id",
        "Model": "LCD",
        "Serial": "1",
        "Metadata": {"XRANDR_name": "DP-1"},
        "Owner": 0,
        "Enabled": True,
        "Colorspace": "rgb",
        "Profiles": [],
    }
    monkeypatch.setattr(bus, "properties", lambda *args: properties)
    monitor = ["DP-1", "Vendor", "LCD", "1"]
    monkeypatch.setattr(
        bus, "mutter", lambda *args: [0, [], [[0, 0, 1, 0, True, [monitor]]]]
    )
    assert bus.scan()[0].enabled
    monitor[3] = "2"
    assert not bus.scan()[0].enabled
