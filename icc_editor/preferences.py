"""Versioned workbench preferences, independent of documents and display state."""

import json

from .presets import atomic, home, read_json


def path():
    return home("config") / "settings.json"


def restore(w):
    try:
        config = read_json(path())
    except (OSError, ValueError):
        return
    if (
        not isinstance(config, dict)
        or type(config.get("version")) is not int
        or config["version"] != 1
    ):
        return
    if config.get("theme") in ("System", "Dark", "Light"):
        w.scheme.setCurrentText(config["theme"])
    for key, spin in (w.increments | {"timeout": w.timeout}).items():
        value = config.get(key)
        if type(value) in (float, int) and spin.minimum() <= value <= spin.maximum():
            if key != "timeout" or type(value) is int:
                spin.setValue(value)
    sizes = config.get("sizes")
    if (
        isinstance(sizes, list)
        and len(sizes) == 3
        and all(type(n) is int and 0 < n < 100000 for n in sizes)
    ):
        w.pane_sizes = sizes
        w.split.setSizes(sizes)
    for key, pane in [("sidebar", w.side), ("inspector", w.right)]:
        if config.get(key) is False:
            pane.hide()
    geometry = config.get("geometry")
    if isinstance(geometry, str) and len(geometry) <= 512:
        try:
            w.restoreGeometry(bytes.fromhex(geometry))
        except ValueError:
            pass


def save(w):
    data = {
        "version": 1,
        "theme": w.scheme.currentText(),
        "geometry": bytes(w.saveGeometry()).hex(),
        "sizes": w.pane_sizes,
        "sidebar": not w.side.isHidden(),
        "inspector": not w.right.isHidden(),
        "timeout": w.timeout.value(),
        **{key: spin.value() for key, spin in w.increments.items()},
    }
    atomic(path(), json.dumps(data, indent=2).encode())
