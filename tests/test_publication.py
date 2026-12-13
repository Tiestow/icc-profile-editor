import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from test_system import Fake, b, left

from icc_editor import system
from icc_editor.bus import COLOR, ROOT, Bus
from icc_editor.lcms import srgb
from icc_editor.system import Manager


def test_directory_watcher(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    folder = tmp_path / "icc"
    api = Fake()
    seen = {}
    data = srgb()
    link = os.link

    def watch(src, dst):
        assert Path(src).parent != folder
        assert list(folder.iterdir()) == []
        link(src, dst)
        for file in folder.iterdir():
            assert file.read_bytes() == data
            seen[str(file)] = b

    monkeypatch.setattr(os, "link", watch)
    api.lookup = seen.get
    Manager(api, tmp_path / "state").install(left, data)
    assert list(seen) == [
        str(folder / f"icc-editor-{hashlib.sha256(data).hexdigest()}.icc")
    ]
    assert api.devices[0].default_path == b.path


def test_concurrent_publication(tmp_path):
    path = tmp_path / "icc/result.icc"
    inputs = [srgb(2), srgb(4)]

    def publish(data):
        try:
            system.publish_icc(path, data)
            return data
        except FileExistsError:
            return None

    with ThreadPoolExecutor(2) as pool:
        winners = [v for v in pool.map(publish, inputs) if v]
    assert winners == [path.read_bytes()]
    assert list(tmp_path.iterdir()) == [path.parent]
    assert list(path.parent.iterdir()) == [path]


@pytest.mark.parametrize("operation", ["link", "fsync"])
def test_failed_publication(tmp_path, monkeypatch, operation):
    path = tmp_path / "icc/result.icc"

    def fail(*args):
        raise OSError("failure")

    monkeypatch.setattr(os, operation, fail)
    with pytest.raises(OSError):
        system.publish_icc(path, srgb())
    assert list(tmp_path.iterdir()) == [path.parent]
    assert not list(path.parent.iterdir())


@pytest.mark.parametrize(
    "case", ["stale", "foreign", "checksum", "unrelated", "valid", "different"]
)
def test_id_conflict(tmp_path, monkeypatch, case):
    api = Fake()
    bus = Bus()
    data = srgb()
    digest = hashlib.md5(data, usedforsecurity=False).hexdigest()
    path = tmp_path / "icc/final.icc"
    path.parent.mkdir()
    path.write_bytes(data)
    other = path.with_name("tmp87gucvp2" if case != "unrelated" else "original.icc")
    if case in ("valid", "different"):
        other.write_bytes(data if case == "valid" else b"different")

    def call(*args):
        assert args == (ROOT, COLOR, "FindProfileById", "s", "icc-" + digest)
        return ["/existing"]

    bus.call = call
    bus.properties = lambda *_: {
        "ProfileId": "icc-" + digest,
        "Owner": os.getuid() + int(case == "foreign"),
        "Filename": str(other),
        "Metadata": {"FILE_checksum": digest if case != "checksum" else "bad"},
    }
    api.by_content_id = bus.by_content_id
    api.lookup = lambda file: None

    def conflict(*args):
        raise RuntimeError(COLOR + ".AlreadyExists")

    api.register = conflict
    monkeypatch.setattr(system, "REGISTRATION_WAIT", 0)
    manager = Manager(api, tmp_path)
    if case == "valid":
        assert manager.registered(left, path, data).path == "/existing"
        assert other.read_bytes() == data
    else:
        with pytest.raises(
            RuntimeError,
            match="sign out" if case == "stale" else "different export description",
        ):
            manager.registered(left, path, data)
    assert not api.calls and path.read_bytes() == data


def test_manual_watch(tmp_path, monkeypatch):
    from icc_editor.writer import export

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    path = tmp_path / "icc" / "manual.icc"
    path.parent.mkdir()
    data = srgb()
    seen = []
    link = os.link

    def watch(src, dest):
        assert Path(src).parent != path.parent
        link(src, dest)
        seen.append(path.read_bytes())

    monkeypatch.setattr(os, "link", watch)
    export(path, data)
    assert seen == [data]
    with pytest.raises(FileExistsError):
        export(path, data)


def test_export_alias_and_disk_full(tmp_path, monkeypatch):
    import errno

    from icc_editor.writer import export

    folder = tmp_path / "icc"
    folder.mkdir()
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    alias = tmp_path / "alias"
    alias.symlink_to(folder)
    path = alias / "export.icc"
    path.symlink_to(tmp_path / "missing")
    with pytest.raises(FileExistsError):
        export(path, srgb())
    assert path.is_symlink()

    def full(*args):
        raise OSError(errno.ENOSPC, "full")

    monkeypatch.setattr(os, "fsync", full)
    with pytest.raises(OSError, match="full"):
        export(alias / "other.icc", srgb())
    assert list(alias.iterdir()) == [path]
    assert set(tmp_path.iterdir()) == {folder, alias}
