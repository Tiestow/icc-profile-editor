import pytest

from icc_editor.presets import Library, preset


def test_store(tmp_path):
    lib = Library(tmp_path)
    p = preset("Warm", {"blue_gain": 85}, "DP-1", True)
    lib.save(p)
    lib.save(preset("Copy", p["values"]))
    assert Library(tmp_path).items["Warm"] == p
    lib.save(p | {"name": "Sunset"}, "Warm")
    lib.delete("Copy")
    assert list(Library(tmp_path).items) == ["Sunset"]
    with pytest.raises(ValueError):
        lib.save(lib.items["Sunset"])


@pytest.mark.parametrize(
    "change",
    [
        {"version": 2},
        {"values": {"gamma": -1}},
        {"name": " "},
        {"linear": 1},
        {"monitor": 3},
    ],
)
def test_bad(tmp_path, change):
    with pytest.raises(ValueError):
        Library(tmp_path).save(preset("A", {}) | change)


def test_stale_rename(tmp_path):
    with pytest.raises(ValueError):
        Library(tmp_path).save(preset("New", {}), "Gone")


def test_concurrent_updates(tmp_path):
    a, b = Library(tmp_path), Library(tmp_path)
    a.save(preset("A", {}))
    b.save(preset("B", {}))
    assert set(Library(tmp_path).items) == {"A", "B"}
    b.save(preset("A", {"gamma": 1.5}), "A")
    with pytest.raises(ValueError):
        a.delete("A")
