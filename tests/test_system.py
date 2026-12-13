import pytest

from icc_editor.system import Device, Entry, Manager, select

a = Entry("/a", "A", "/a.icc")
b = Entry("/b", "B", "/b.icc")
left = Device("/left", "id", "DP-1", "Vendor", "Model", "serial", True, (a, b))
right = Device("/right", "other", "DP-2", "Vendor", "Model", "two", True, (b,))


class Fake:
    def __init__(self):
        self.devices = [left, right]
        self.calls = []

    def scan(self):
        return self.devices

    def device_call(self, d, method, *args):
        self.calls.append((d.path, method, args))
        if method == "MakeProfileDefault":
            from dataclasses import replace

            self.devices[0] = replace(
                d, profiles=tuple(sorted(d.profiles, key=lambda x: x.path != args[0]))
            )


def test_targeting(tmp_path):
    api = Fake()
    m = Manager(api, tmp_path)
    assert select(api.scan(), left.key) == left
    m.assign(left, b)
    assert api.calls == [("/left", "MakeProfileDefault", ("/b",))]
    m.restore(api.scan()[0])
    assert api.devices == [left, right]
    api.devices = [right]
    with pytest.raises(RuntimeError):
        m.assign(left, b)
    assert len(api.calls) == 2


def test_changed():
    with pytest.raises(RuntimeError):
        select([left, left], left.key)


def test_install(tmp_path, monkeypatch):
    from dataclasses import replace

    from icc_editor.lcms import srgb

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    api = Fake()
    api.devices[0] = replace(left, profiles=(a,))
    api.lookup = lambda file: b

    def add(d, method, *args):
        assert method == "AddProfile"
        assert args == ("hard", b.path)
        api.devices[0] = replace(left, profiles=(b, a))

    api.device_call = add
    source = srgb()
    Manager(api, tmp_path).install(api.devices[0], source)
    assert next((tmp_path / "icc").glob("*.icc")).read_bytes() == source
    assert api.devices[1] == right


def test_mapping():
    from struct import pack

    from icc_editor.system import verify_mapping

    k = "MAPPING_device_id".encode("utf-16-be")
    v = "id2".encode("utf-16-be")
    raw = (
        b"dict" + bytes(4) + pack(">6I", 1, 16, 32, len(k), 32 + len(k), len(v)) + k + v
    )
    with pytest.raises(ValueError):
        verify_mapping(left, raw)


def test_distributor_mapping():
    from struct import pack

    from icc_editor.inspection import metadata
    from icc_editor.lcms import srgb
    from icc_editor.profile import Profile
    from icc_editor.system import installation_copy
    from icc_editor.writer import rebuild

    records = [
        ("MAPPING_device_id", "elsewhere"),
        ("EDID_model", left.model),
        ("EDID_md5", "different"),
        ("License", "Test"),
    ]
    tag = bytearray(b"dict" + bytes(4) + pack(">II", len(records), 16))
    text = bytearray()
    for pair in records:
        for value in pair:
            encoded = value.encode("utf-16-be")
            tag.extend(pack(">II", 16 + len(records) * 16 + len(text), len(encoded)))
            text.extend(encoded)
    p = Profile(srgb())
    p = Profile(rebuild(p.data, p.tags | {b"meta": bytes(tag + text)}))
    installed = Profile(installation_copy(left, p))
    assert list(metadata(installed.tags[b"meta"])) == records[1::2]
    assert list(metadata(p.tags[b"meta"])) == records
