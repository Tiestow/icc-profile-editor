import json

import pytest

from icc_editor.launcher import install
from icc_editor.presets import Library, home, preset


@pytest.mark.parametrize(
    "kind,folder",
    [
        ("data", ".local/share"),
        ("config", ".config"),
        ("state", ".local/state"),
        ("cache", ".cache"),
    ],
)
@pytest.mark.parametrize("value", [None, "", "relative", "absolute"])
def test_homes(tmp_path, monkeypatch, kind, folder, value):
    monkeypatch.setenv("HOME", str(tmp_path))
    key = f"XDG_{kind.upper()}_HOME"
    monkeypatch.delenv(key, raising=False)
    if value is not None:
        monkeypatch.setenv(key, str(tmp_path) if value == "absolute" else value)
    assert (
        home(kind)
        == (tmp_path if value == "absolute" else tmp_path / folder)
        / "icc-profile-editor"
    )


def test_migration(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    old = tmp_path / ".local/data/icc-profile-editor/presets.json"
    old.parent.mkdir(parents=True)
    other = old.parent.parent / "untouched.icc"
    other.write_bytes(b"keep")
    old.write_text("invalid")
    assert not Library().items
    old.write_text(json.dumps([preset("A", {})]))
    lib = Library()
    assert lib.path == tmp_path / ".local/share/icc-profile-editor/presets.json"
    assert lib.path.read_bytes() == old.read_bytes()
    lib.save(preset("B", {}))
    assert list(Library().items) == ["A", "B"]
    assert len(json.loads(old.read_bytes())) == 1
    assert other.read_bytes() == b"keep"
    install()
    assert (lib.path.parent.parent / "applications/icc-profile-editor.desktop").exists()
    assert (
        lib.path.parent.parent / "icons/hicolor/scalable/apps/icc-profile-editor.svg"
    ).exists()


def test_migration_preserves_exact_bytes_and_competing_writer(tmp_path, monkeypatch):
    from icc_editor import presets

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    old = tmp_path / ".local/data/icc-profile-editor/presets.json"
    old.parent.mkdir(parents=True)
    old.write_text(json.dumps([preset("Warm", {})], indent=2))
    lib = Library()
    assert lib.path.read_bytes() == old.read_bytes()
    lib.path.unlink()
    real_link = presets.os.link

    def race(src, dest):
        dest.write_text("[]")
        real_link(src, dest)

    monkeypatch.setattr(presets.os, "link", race)
    assert not Library().items
    assert old.is_file()


def test_atomic_cleanup(tmp_path):
    from icc_editor.presets import atomic

    path = tmp_path / "target"
    atomic(path, b"first", exclusive=True)
    with pytest.raises(FileExistsError):
        atomic(path, b"other", exclusive=True)
    assert path.read_bytes() == b"first"
    atomic(path, b"updated")
    assert path.read_bytes() == b"updated"
    assert list(tmp_path.iterdir()) == [path]
