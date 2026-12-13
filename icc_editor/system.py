"""Profile association policy, independent of D-Bus and Qt."""

import hashlib
import json
import os
import tempfile
import time
from dataclasses import dataclass

from .inspection import metadata
from .presets import atomic, home, read_json
from .profile import Profile, number


@dataclass(frozen=True)
class Entry:
    path: str
    name: str
    file: str


@dataclass(frozen=True)
class Device:
    path: str
    id: str
    connector: str
    vendor: str
    model: str
    serial: str
    enabled: bool
    profiles: tuple[Entry, ...]
    edid: str = ""

    @property
    def key(self):
        return json.dumps(
            [self.id, self.connector, self.serial, self.edid], ensure_ascii=False
        )


def select(devices, key):
    matches = [d for d in devices if d.key == key]
    if len(matches) != 1 or not matches[0].enabled:
        raise RuntimeError(
            "Display disconnected, disabled or ambiguous. Refresh displays."
        )
    return matches[0]


class Manager:
    def __init__(self, api, state=None):
        self.api = api
        self.state = state or home("state")

    def record(self, d):
        return self.state / (hashlib.sha256(d.key.encode()).hexdigest() + ".json")

    def current(self, d):
        found = select(self.api.scan(), d.key)
        if found.path != d.path or found.profiles[:1] != d.profiles[:1]:
            raise RuntimeError("The default profile changed. Refresh and retry.")
        return found

    def assign(self, d, entry):
        current = self.current(d)
        if current.profiles and current.profiles[0] == entry:
            return
        if current.profiles:
            atomic(self.record(d), json.dumps(current.profiles[0].path).encode())
        if entry not in current.profiles:
            self.api.device_call(current, "AddProfile", "hard", entry.path)
            updated = select(self.api.scan(), d.key)
            if updated.path != d.path or entry not in updated.profiles:
                raise RuntimeError("Profile association failed")
            if updated.profiles[0] == entry:
                return
            current = self.current(d)
        self.api.device_call(current, "MakeProfileDefault", entry.path)
        if select(self.api.scan(), d.key).profiles[:1] != (entry,):
            raise RuntimeError("colord did not confirm the requested default")

    def restore(self, d):
        if self.record(d).exists():
            path = read_json(self.record(d))
            for entry in d.profiles:
                if entry.path == path:
                    self.assign(d, entry)
                    return
        raise RuntimeError("No previous profile is available for this display")

    def install(self, d, data):
        self.current(d)
        p = Profile(data)
        data = installation_copy(d, p)
        folder = home().parent / "icc"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / ("icc-editor-" + hashlib.sha256(data).hexdigest() + ".icc")
        if not path.exists():
            with tempfile.NamedTemporaryFile(dir=folder, prefix=".editor-") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
                os.link(f.name, path)
        if path.is_symlink() or path.read_bytes() != data:
            raise ValueError("Installed file conflict")
        for _ in range(25):
            entry = self.api.lookup(str(path))
            if entry:
                # GNOME may already have selected a profile via its embedded mapping.
                current = select(self.api.scan(), d.key)
                if current.profiles[:1] == (entry,) and d.profiles[:1] != (entry,):
                    if d.profiles:
                        atomic(self.record(d), json.dumps(d.profiles[0].path).encode())
                else:
                    self.assign(d, entry)
                return
            time.sleep(0.2)
        raise RuntimeError(
            f"GNOME has not registered {path}. Check Color settings or sign in again."
        )


def verify_mapping(d, tag):
    if not tag:
        return
    entries = list(metadata(tag))
    if tag[:4] != b"dict" or len(entries) != number(tag, 8):
        raise ValueError("Cannot verify display bindings in metadata")
    expected = {"MAPPING_device_id": d.id, "EDID_md5": d.edid}
    for key, value in entries:
        if key in expected and (not value or value != expected[key]):
            raise ValueError(
                "Profile bound to another display. Open the selected display's source first."
            )


def installation_copy(d, p):
    from .writer import rebuild

    tag = p.tags.get(b"meta", b"")
    try:
        verify_mapping(d, tag)
        return p.data
    except ValueError:
        entries = list(metadata(tag))
        if len(entries) != number(tag, 8) or dict(entries).get("EDID_model") != d.model:
            raise
    # Keep all offsets into the dictionary payload stable. Only compact the
    # record directory, dropping bindings from another unit of the same model.
    stride = number(tag, 12)
    kept = [
        tag[16 + i * stride : 16 + (i + 1) * stride]
        for i, (k, _) in enumerate(entries)
        if k not in ("MAPPING_device_id", "EDID_md5")
    ]
    new = bytearray(tag)
    new[8:12] = len(kept).to_bytes(4, "big")
    new[16 : 16 + len(entries) * stride] = b"".join(kept).ljust(
        len(entries) * stride, b"\0"
    )
    data = rebuild(p.data, p.tags | {b"meta": bytes(new)})
    verify_mapping(d, Profile(data).tags[b"meta"])
    return data
