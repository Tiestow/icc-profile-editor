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
    from icc_editor.system import Entry

    properties["Profiles"] = ["/a", "/b"]
    monkeypatch.setattr(bus, "profile", lambda path: Entry(path, path, ""))

    def call(path, iface, method, sig, *args):
        if method == "GetDevicesByKind":
            return [["/display"]]
        assert (path, iface, method, sig, args) == (
            "/display",
            "org.freedesktop.ColorManager.Device",
            "GetProfileForQualifiers",
            "as",
            (["*"],),
        )
        return ["/b"]

    monkeypatch.setattr(bus, "call", call)
    device = bus.scan()[0]
    assert device.default.path == "/b"
    assert [p.path for p in device.profiles] == ["/a", "/b"]
    monitor[3] = "2"
    assert not bus.scan()[0].enabled


def test_explicit_registration(monkeypatch, tmp_path):
    import os

    bus = Bus()
    path = tmp_path / "generated.icc"
    path.write_bytes(b"test")

    def call(root, color, method, sig, identifier, scope, index, props, *, fds):
        assert (method, sig, scope, index) == (
            "CreateProfileWithFd",
            "ssha{ss}",
            "normal",
            0,
        )
        assert props["Filename"] == str(path)
        assert identifier == "icc-" + props["FILE_checksum"]
        assert os.read(fds[index], 4) == b"test"

    monkeypatch.setattr(bus, "call", call)
    bus.register(path, b"test")
    with pytest.raises(RuntimeError):
        bus.register(path, b"changed")


def test_global_descriptions(tmp_path, monkeypatch):
    from icc_editor.lcms import srgb
    from icc_editor.profile import Profile
    from icc_editor.writer import render

    file = tmp_path / "other.icc"
    file.write_bytes(render(Profile(srgb()), "Original description", {}))
    bus = Bus()

    def call(root, color, method):
        assert method == "GetProfiles"
        return [["/other", "/unbound"]]

    monkeypatch.setattr(bus, "call", call)
    monkeypatch.setattr(
        bus,
        "properties",
        lambda path, kind: {
            "Title": path[1:],
            "Filename": str(file) if path == "/other" else "",
        },
    )
    assert {e.name for e in bus.descriptions()} == {
        "other",
        "unbound",
        "Original description",
    }


def test_discovery_limits(monkeypatch):
    from threading import Event

    bus = Bus()
    cancel = Event()
    cancel.set()
    with pytest.raises(InterruptedError):
        bus.discover(cancel)
    bus.deadline = 1
    with pytest.raises(TimeoutError):
        bus.remaining()
    bus.close()


def test_catalogue_signal_and_retry(monkeypatch):
    from queue import SimpleQueue
    from threading import Event

    from icc_editor.bus import COLOR, BusType, CatalogWatcher, MessageType

    watcher = CatalogWatcher.__new__(CatalogWatcher)
    watcher.stop = Event()
    watcher.results = SimpleQueue()
    handlers = []
    conn = SimpleNamespace(connected=True, add_message_handler=handlers.append)

    async def request(bus, *args):
        assert args[3] == "AddMatch"
        bus.connections[BusType.SYSTEM] = conn

    monkeypatch.setattr(Bus, "request", request)
    attempts = []

    def descriptions(bus):
        attempts.append(1)
        if len(attempts) == 2:
            raise TimeoutError
        return len(attempts)

    monkeypatch.setattr(Bus, "descriptions", descriptions)
    now = [0]
    monkeypatch.setattr("icc_editor.bus.monotonic", lambda: now[0])

    async def pause(seconds):
        if now[0] == 0:
            handlers[0](
                SimpleNamespace(
                    message_type=MessageType.SIGNAL,
                    interface=COLOR,
                    member="ProfileAdded",
                )
            )
            now[0] = 1
        elif now[0] == 1:
            now[0] = 40
        else:
            watcher.stop.set()

    monkeypatch.setattr("icc_editor.bus.asyncio.sleep", pause)
    monkeypatch.setattr(Bus, "close", lambda b: b.runner.close())
    watcher.run()
    assert len(handlers) == 1
    assert [watcher.results.get_nowait(), watcher.results.get_nowait()] == [1, 3]


def test_cancel_inflight_read(monkeypatch):
    import asyncio
    from threading import Event

    cancel = Event()
    bus = Bus()

    async def delayed(*args):
        cancel.set()
        await asyncio.sleep(10)

    monkeypatch.setattr(bus, "request", delayed)
    with pytest.raises(InterruptedError):
        bus.discover(cancel)
    assert bus.cancel is None and bus.deadline is None
    bus.close()
