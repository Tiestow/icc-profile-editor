import pytest

from icc_editor.system import Device, Entry, Manager, select

a = Entry("/a", "A", "/a.icc")
b = Entry("/b", "B", "/b.icc")
left = Device(
    "/left",
    "id",
    "DP-1",
    "Vendor",
    "Model",
    "serial",
    True,
    (a, b),
    default_path=a.path,
)
right = Device(
    "/right", "other", "DP-2", "Vendor", "Model", "two", True, (b,), default_path=b.path
)


class Fake:
    def by_content_id(self, data, folder):
        return None

    def catalog(self):
        return []

    def __init__(self):
        self.devices = [left, right]
        self.calls = []

    def relation(self, d, path):
        return "hard"

    def scan(self):
        return self.devices

    def device_call(self, d, method, *args):
        self.calls.append((d.path, method, args))
        if method == "MakeProfileDefault":
            from dataclasses import replace

            self.devices[0] = replace(
                d,
                default_path=args[0],
                profiles=tuple(sorted(d.profiles, key=lambda x: x.path != args[0])),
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
        api.devices[0] = replace(left, profiles=(b, a), default_path=b.path)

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


def test_registration_retry_and_conflict(tmp_path, monkeypatch):
    from icc_editor.lcms import srgb

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    api = Fake()
    m = Manager(api, tmp_path)
    api.lookup = lambda file: None
    attempts = []

    def register(path, data):
        attempts.append(path)
        raise RuntimeError("denied")

    api.register = register
    monkeypatch.setattr("icc_editor.system.REGISTRATION_WAIT", 0)
    data = srgb()
    with pytest.raises(RuntimeError, match="Registration.*denied") as error:
        m.install(left, data)
    (path,) = attempts
    assert path.parent == tmp_path / ".local/share/icc"
    assert str(path) in str(error.value)
    assert not api.calls

    def retry(path, data):
        api.lookup = lambda file: b

    api.register = retry
    m.install(left, data)
    assert len(list(path.parent.glob("*.icc"))) == 1
    m.restore(api.devices[0])
    assert api.devices[0] == left
    path.write_bytes(b"other")
    with pytest.raises(RuntimeError, match="Installation"):
        m.install(left, data)
    assert path.read_bytes() == b"other"


@pytest.mark.parametrize("stage", ["Activation", "Association", "Registration"])
def test_partial_install(tmp_path, monkeypatch, stage):
    from dataclasses import replace

    from icc_editor.lcms import srgb

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    api = Fake()

    def lookup(file):
        if stage == "Registration":
            api.devices[0] = replace(
                left, default_path="/c", profiles=(Entry("/c", "C", ""), a)
            )
        return Entry("/c", "C", "") if stage == "Association" else b

    api.lookup = lookup
    api.device_call = lambda *args: None
    with pytest.raises(RuntimeError, match=stage) as error:
        Manager(api, tmp_path).install(left, srgb())
    assert "GNOME" in str(error.value)


def test_retry_existing_auto_activation_preserves_restore(tmp_path, monkeypatch):
    import hashlib
    from dataclasses import replace

    from icc_editor.lcms import srgb

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    api = Fake()
    m = Manager(api, tmp_path)
    data = srgb()
    path = (
        tmp_path / "icc" / ("icc-editor-" + hashlib.sha256(data).hexdigest() + ".icc")
    )
    path.parent.mkdir()
    path.write_bytes(data)

    def lookup(file):
        api.devices[0] = replace(left, profiles=(b, a), default_path=b.path)
        return b

    api.lookup = lookup
    m.install(left, data)
    m.restore(api.devices[0])
    assert api.devices[0] == left


def test_changed_path_same_identity_blocks_activation(tmp_path):
    from dataclasses import replace

    api = Fake()
    api.devices = [replace(left, path="/replacement")]
    with pytest.raises(RuntimeError, match="changed"):
        Manager(api, tmp_path).assign(left, b)
    assert not api.calls


def test_set_existing_refuses_black(tmp_path):
    from icc_editor.lcms import srgb
    from icc_editor.profile import Profile
    from icc_editor.writer import render

    file = tmp_path / "black.icc"
    file.write_bytes(render(Profile(srgb()), "Test", {"brightness": 0}))
    api = Fake()
    with pytest.raises(ValueError, match="too dark"):
        Manager(api, tmp_path).select_existing(left, Entry("/c", "Black", str(file)))
    assert not api.calls


@pytest.mark.parametrize("mode", ["delayed", "soft", "conflict", "ignored"])
def test_verify_activation(mode, tmp_path, monkeypatch):
    from dataclasses import replace

    from icc_editor import system

    monkeypatch.setattr(system.time, "sleep", lambda _: None)
    api = Fake()
    c = Entry("/c", "Other", "")
    device = replace(left, profiles=(b, a, c), default_path=a.path)
    api.devices[0] = device
    calls = []
    reads = 0

    def scan():
        nonlocal reads
        if calls:
            reads += 1
            if mode == "conflict":
                api.devices[0] = replace(device, default_path=c.path)
            if (mode == "delayed" and reads >= 3) or len(calls) == 2:
                api.devices[0] = replace(device, default_path=b.path)
        return api.devices

    api.scan = scan
    api.device_call = lambda d, *args: calls.append((d.path, *args))
    api.relation = lambda d, path: "soft" if mode == "soft" else "hard"
    m = Manager(api, tmp_path)
    m.assign(device, replace(a, name="Changed title"))
    assert not calls
    if mode in ("ignored", "conflict"):
        with pytest.raises(
            RuntimeError, match="changed" if mode == "conflict" else "confirm"
        ):
            m.assign(device, b)
    else:
        m.assign(device, b)
        assert m.previous_entry(api.devices[0]) == a
    expected = [(device.path, "MakeProfileDefault", b.path)]
    if mode == "soft":
        expected.append((device.path, "AddProfile", "hard", b.path))
    assert calls == expected
    assert api.devices[0].profiles == (b, a, c) and api.devices[1] == right


def test_reuse_other_filename(tmp_path, monkeypatch):
    from icc_editor.lcms import srgb

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    api = Fake()
    data = srgb()
    path = tmp_path / "original.icc"
    path.write_bytes(data)
    other = Entry(b.path, "Original", str(path))
    api.catalog = lambda: [other]
    api.lookup = lambda file: other if file == str(path) else None
    api.register = lambda *_: pytest.fail("duplicate registration")
    Manager(api, tmp_path).install(left, data)
    assert api.devices[0].default_path == b.path
    assert not (tmp_path / "icc").exists()


def test_conflicting_registration(tmp_path, monkeypatch):
    from icc_editor.lcms import srgb

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr("icc_editor.system.REGISTRATION_WAIT", 0)
    api = Fake()
    data = srgb()
    path = tmp_path / "other.icc"
    path.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
    api.catalog = lambda: [Entry("/other", "sRGB built-in", str(path))]
    api.lookup = lambda file: None

    def conflict(*args):
        raise RuntimeError(
            "CreateProfileWithFd failed · org.freedesktop.ColorManager.AlreadyExists"
        )

    api.register = conflict
    with pytest.raises(RuntimeError, match="different export description"):
        Manager(api, tmp_path).install(left, data)
    assert not api.calls


def test_registration_race_other_filename(tmp_path, monkeypatch):
    from icc_editor.lcms import srgb

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr("icc_editor.system.REGISTRATION_WAIT", 0)
    api = Fake()
    data = srgb()
    path = tmp_path / "race.icc"
    other = Entry(b.path, "Race", str(path))
    api.lookup = lambda file: other if file == str(path) else None

    def conflict(*args):
        path.write_bytes(data)
        api.catalog = lambda: [other]
        raise RuntimeError("org.freedesktop.ColorManager.AlreadyExists")

    api.register = conflict
    Manager(api, tmp_path).install(left, data)
    assert api.devices[0].default_path == b.path


def test_invalid_metadata():
    from struct import pack

    from icc_editor.system import verify_mapping

    for start, size in [(500, 2), (32, 1), (32, 8), (12, 2), (34, 2)]:
        with pytest.raises(ValueError):
            verify_mapping(
                left,
                pack(">4s7I", b"dict", 0, 1, 16, start, size, 32, 2) + b"\x00A\xd8\x00",
            )


@pytest.mark.parametrize(
    "pairs",
    [
        [("EDID_md5", "hash"), ("EDID_md5", "other")],
        [("MAPPING_device_id", "id"), ("EDID_md5", "other"), ("EDID_model", "Model")],
    ],
)
def test_ambiguous_bindings(pairs):
    from dataclasses import replace
    from struct import pack

    from icc_editor.lcms import srgb
    from icc_editor.profile import Profile
    from icc_editor.system import installation_copy
    from icc_editor.writer import rebuild

    table = bytearray(pack(">4sIII", b"dict", 0, len(pairs), 16))
    payload = bytearray()
    for pair in pairs:
        for field in pair:
            raw = field.encode("utf-16-be")
            table.extend(pack(">II", 16 + 16 * len(pairs) + len(payload), len(raw)))
            payload.extend(raw)
    p = Profile(srgb())
    source = Profile(rebuild(p.data, p.tags | {b"meta": bytes(table + payload)}))
    with pytest.raises(ValueError):
        installation_copy(replace(left, edid="hash"), source)
