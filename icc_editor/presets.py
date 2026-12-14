import fcntl
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .curves import settings
from .files import bounded, regular


def xdg(kind="data"):
    default = (
        Path.home()
        / {
            "data": ".local/share",
            "config": ".config",
            "cache": ".cache",
            "state": ".local/state",
        }[kind]
    )
    path = Path(os.environ.get(f"XDG_{kind.upper()}_HOME", default))
    return path if path.is_absolute() else default


def home(kind="data"):
    return xdg(kind) / "icc-profile-editor"


def atomic(path, data, *, exclusive=False):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with temp:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        if exclusive:
            os.link(temp.name, path)
        else:
            os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def json_bytes(path):
    return bounded(path, 4 * 1024**2)


def parse_json(data):
    try:
        return json.loads(data)
    except RecursionError as exc:
        raise ValueError("Invalid JSON structure") from exc


def read_json(path):
    return parse_json(json_bytes(path))


def preset(name, values, monitor="", linear=False):
    if (
        not isinstance(name, str)
        or not name.strip()
        or not name.isprintable()
        or len(name) > 80
    ):
        raise ValueError("Enter a preset name of 1–80 printable characters")
    if type(linear) is not bool or not isinstance(monitor, str) or len(monitor) > 512:
        raise ValueError("Invalid preset fields")
    return {
        "version": 1,
        "name": name,
        "values": settings(values),
        "linear": linear,
        "monitor": monitor,
    }


def checked(p):
    if (
        not isinstance(p, dict)
        or set(p) != {"name", "values", "monitor", "linear", "version"}
        or type(p["version"]) is not int
        or p["version"] != 1
    ):
        raise ValueError("Expected a version 1 adjustment preset")
    return preset(p["name"], p["values"], p["monitor"], p["linear"])


class Library:
    def __init__(self, root=None):
        self.path = (root or home()) / "presets.json"
        if root is None and not self.path.exists():
            with self.lock() as handle:
                fcntl.flock(handle, fcntl.LOCK_EX)
                if not self.path.exists():
                    self.migrate()
        self.items = {}
        if self.path.exists():
            records = read_json(self.path)
            if not isinstance(records, list):
                raise ValueError("Invalid library")
            for record in records:
                p = checked(record)
                self.items[p["name"]] = p

    def lock(self):
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        return regular(self.path.with_suffix(".lock"), lock=True)

    def migrate(self):
        old = Path.home() / ".local/data/icc-profile-editor/presets.json"
        if old.is_symlink() or old.parent.is_symlink() or not old.is_file():
            return
        try:
            data = json_bytes(old)
            records = parse_json(data)
            if not isinstance(records, list):
                return
            for record in records:
                checked(record)
        except ValueError:
            return
        try:
            atomic(
                self.path,
                data,
                exclusive=True,
            )
        except FileExistsError:
            pass

    def save(self, p, previous=None):
        self.mutate(previous, checked(p))

    def delete(self, name):
        self.mutate(name, None)

    def mutate(self, previous, p):
        with self.lock() as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            items = Library(self.path.parent).items
            if previous:
                if previous not in items or items[previous] != self.items.get(previous):
                    raise ValueError(
                        "Preset changed or removed in another window. Reopen the library."
                    )
                del items[previous]
            if p:
                if p["name"] in items:
                    raise ValueError("Choose a new preset name")
                items[p["name"]] = p
            self.write(items)

    def write(self, items):
        raw = json.dumps(list(items.values()), indent=2).encode()
        if len(raw) > 4 * 1024**2:
            raise ValueError("Preset library full")
        atomic(self.path, raw)
        self.items = items
