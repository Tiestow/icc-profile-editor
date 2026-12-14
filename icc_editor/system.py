"""Profile association policy, independent of D-Bus and Qt."""

import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from struct import unpack_from
from tempfile import NamedTemporaryFile

import numpy as np

from .files import bounded
from .presets import atomic, home, read_json, xdg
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
    default_path: str = ""

    def associated(self, path):
        return next((entry for entry in self.profiles if entry.path == path), None)

    @property
    def default(self):
        return self.associated(self.default_path)

    @property
    def journal_profile(self):
        return [self.default_path] if self.default_path else []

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


def check_output(curves):
    c = np.asarray(curves)
    if (
        c.ndim != 2
        or c.shape[0] != 3
        or c.shape[1] < 2
        or c.dtype.kind not in "iuf"
        or not np.isfinite(c).all()
        or c.min() < 0
        or c.max() > 1
    ):
        raise ValueError("Invalid RGB ramp representation")
    c = c.astype(float)
    delta = np.diff(c)
    sampled = resample(c, 256)
    issues = []
    if np.max(np.mean(sampled, axis=1)) < 0.05 or c[:, -1].max() < 0.1:
        issues.append("Output is nearly black or too dark")
    if np.any((np.abs(np.diff(sampled)) < 1 / 65535).mean(axis=1) > 0.55):
        issues.append("Excessive flat regions")
    if np.any((c.max(axis=1) > 0.4) & ((c > 0.25).mean(axis=1) < 0.05)):
        issues.append("Isolated bright peaks")
    if sampled[:, 96:160].mean() < 0.04:
        issues.append("Midtones may be invisible")
    if np.any(
        np.percentile(sampled, 95, axis=1) - np.percentile(sampled, 5, axis=1) < 0.08
    ):
        issues.append("Insufficient effective tonal range")
    if np.abs(delta).max() > max(0.3, 2 / (c.shape[1] - 1)):
        issues.append("Severe discontinuities")
    if np.max(np.maximum.accumulate(c, axis=1) - c) > 0.1:
        issues.append("Severe non-monotonic behavior")
    return issues


def resample(c, n):
    x = np.linspace(0, 1, n)
    return np.array([np.interp(x, np.linspace(0, 1, len(row)), row) for row in c])


def hardware(ramps):
    if (
        len(ramps) != 3
        or len(ramps[0]) < 2
        or any(
            len(row) != len(ramps[0])
            or any(type(v) is not int or not 0 <= v <= 65535 for v in row)
            for row in ramps
        )
    ):
        raise ValueError("Invalid hardware RGB ramps")
    return len(ramps[0])


REGISTRATION_WAIT = 3.0


class Manager:
    def __init__(self, api, state=None):
        self.api = api
        self.state = state or home("state")

    def record(self, d):
        return self.state / (hashlib.sha256(d.key.encode()).hexdigest() + ".json")

    def target(self, d):
        found = select(self.api.scan(), d.key)
        if found.path != d.path or found.model != d.model or found.vendor != d.vendor:
            raise RuntimeError("Display changed. Refresh and retry.")
        return found

    def current(self, d):
        found = self.target(d)
        if found.default_path != d.default_path:
            raise RuntimeError("The default profile changed. Refresh and retry.")
        return found

    def previous(self, d):
        record = self.record(d)
        if not record.exists():
            return None
        saved = read_json(record)
        if isinstance(saved, dict):
            # A failed attempt may have left the original default in place.
            if d.default_path and saved.get("previous") == d.default_path:
                return saved.get("fallback")
            return saved.get("previous")
        return saved

    def remember(self, d):
        if d.default_path:
            saved = {"previous": d.default_path, "fallback": self.previous(d)}
            atomic(self.record(d), json.dumps(saved).encode())

    def assign(self, d, entry):
        current = self.current(d)
        if current.default_path == entry.path:
            return
        self.remember(d)
        self.activate(d, entry)

    def activate(self, d, entry):
        current = self.current(d)
        if not current.associated(entry.path):
            try:
                self.api.device_call(current, "AddProfile", "hard", entry.path)
                updated = self.target(d)
                if not updated.associated(entry.path):
                    raise RuntimeError("colord did not confirm the association")
                if updated.default_path == entry.path:
                    return
                current = self.current(d)
                if not current.associated(entry.path):
                    raise RuntimeError("Association disappeared")
            except Exception as exc:
                raise RuntimeError(
                    f"Association failed. {exc or 'Check colord.'}"
                ) from exc
        try:
            self.api.device_call(current, "MakeProfileDefault", entry.path)
            if self.confirmed(d, entry.path):
                return
            # colord 1.4.8 skips internal slot zero during soft promotion.
            # Only upgrade a confirmed residual soft mapping, in place.
            if self.api.relation(d, entry.path) == "soft":
                current = self.current(d)
                if not current.associated(entry.path):
                    raise RuntimeError("Association disappeared")
                self.api.device_call(current, "AddProfile", "hard", entry.path)
                if self.confirmed(d, entry.path):
                    return
            raise RuntimeError(
                "colord did not confirm the requested default. Check GNOME Color before retrying."
            )
        except Exception as exc:
            raise RuntimeError(f"Activation failed. {exc}") from exc

    def confirmed(self, d, path):
        for delay in (0, 0.05, 0.15, 0.3):
            if delay:
                time.sleep(delay)
            current = self.target(d)
            if not current.associated(path):
                raise RuntimeError("Association disappeared")
            if current.default_path == path:
                return True
            if current.default_path != d.default_path:
                raise RuntimeError(
                    "Default changed externally. Refresh before retrying."
                )
        return False

    def select_existing(self, d, entry, approve=lambda _: False):
        problems = check_output(Profile.open(entry.file).base)
        if problems and not approve(problems):
            raise ValueError(", ".join(problems) + " · confirmation required")
        self.assign(d, entry)

    def previous_entry(self, d):
        path = self.previous(d)
        for entry in d.profiles:
            if entry.path == path:
                return entry
        raise RuntimeError("No previous profile is available for this display")

    def restore(self, d):
        self.assign(d, self.previous_entry(d))

    def identical(self, data):
        try:
            entries = self.api.catalog()
        except (RuntimeError, OSError):
            # A failed optional catalogue query must not disable filename lookup.
            return None
        for entry in entries:
            candidate = Path(entry.file)
            if not candidate.is_absolute():
                continue
            try:
                verify_file(candidate, data)
            except (OSError, ValueError):
                continue
            found = self.api.lookup(entry.file)
            if found and found.path == entry.path:
                return found
        return None

    def registered(self, d, path, data):
        deadline = time.monotonic() + REGISTRATION_WAIT
        delay = 0.05
        while True:
            entry = self.api.lookup(str(path))
            if entry:
                return entry
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(delay, remaining))
            delay = min(delay * 2, 0.5)
        existing = self.identical(data)
        if existing:
            return existing
        self.current(d)
        verify_file(path, data)
        try:
            self.api.register(path, data)
        except Exception as exc:
            # Mutter may have registered it between lookup and creation.
            conflict = str(exc).endswith(".AlreadyExists")
            if conflict:
                candidate = self.api.by_content_id(data, path.parent)
                if candidate:
                    try:
                        verify_file(Path(candidate.file), data)
                    except (OSError, ValueError) as error:
                        raise RuntimeError(
                            "The registered ICC file is missing, unreadable or has different contents. "
                            "Check GNOME Color or use a different export description."
                        ) from error
                    return candidate
            entry = self.api.lookup(str(path)) or self.identical(data)
            if entry:
                return entry
            if conflict:
                raise RuntimeError(
                    "colord reports an existing profile ID, but matching contents could not be verified. Check GNOME Color or try a different export description."
                ) from exc
            raise
        entry = self.api.lookup(str(path))
        if not entry:
            raise RuntimeError("colord could not find the installed file")
        return entry

    def install(self, d, data, registered=None):
        try:
            profile = Profile(data)
            check_output(profile.base)
            data = installation_copy(d, profile)
            path = (
                xdg()
                / "icc"
                / ("icc-editor-" + hashlib.sha256(data).hexdigest() + ".icc")
            )
            self.current(d)
            existing = self.identical(data)
            if existing:
                path = Path(existing.file)
            elif not path.exists():
                self.remember(d)
                self.current(d)
                try:
                    publish_icc(path, data)
                except FileExistsError:
                    pass
            verify_file(path, data)
        except Exception as exc:
            raise RuntimeError(
                f"Installation failed. {exc}\nUse Export ICC to save a new copy, then add it under GNOME Settings → Color for the intended display."
            ) from exc
        fallback = f"\nProfile file: {path}\nCheck the default in GNOME Settings → Color. Select the intended display, add or import this file if missing and enable it, or restore your previous profile."
        try:
            entry = existing or self.registered(d, path, data)
            verify_file(path, data)
            if registered:
                registered(entry)
            current = self.target(d)
            if current.default_path == entry.path:
                if d.default_path != entry.path:
                    self.remember(d)
                return entry
            self.current(d)
        except Exception as exc:
            raise RuntimeError(
                f"Registration or target verification failed. {exc}{fallback}"
            ) from exc
        try:
            self.assign(d, entry)
            verify_file(path, data)
            return entry
        except Exception as exc:
            raise RuntimeError(f"{exc}{fallback}") from exc


def publish_icc(path, data):
    """Expose exactly one complete, non-replacing directory entry to Mutter."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder = path.parent.resolve(strict=True)
    watched = (xdg() / "icc").resolve()
    staging = (
        watched.parent
        if folder.is_relative_to(watched)
        else (folder.parent if folder.name == "icc" else folder)
    )
    if staging.is_relative_to(watched) or staging.stat().st_dev != folder.stat().st_dev:
        raise OSError(
            "No same-filesystem staging directory outside the monitored ICC folder"
        )
    with NamedTemporaryFile(dir=staging, prefix=".icc-editor-") as temp:
        if temp.write(data) != len(data):
            raise OSError("Incomplete ICC write")
        temp.flush()
        os.fsync(temp.fileno())
        # The caller validated the ICC, including any installation-only edits.
        verify_file(Path(temp.name), data)
        os.link(temp.name, folder / path.name)


def verify_file(path, data):
    if bounded(path, len(data)) != data:
        raise ValueError("Installed file conflict. No existing file was replaced.")


def validate_localized(raw):
    count = number(raw, 8)
    end = 16 + 12 * count
    if raw[:8] != b"mluc" + bytes(4) or number(raw, 12) != 12 or end > len(raw):
        raise ValueError("Invalid localized metadata")
    for pos in range(16, end, 12):
        size, start = unpack_from(">II", raw, pos + 4)
        if start < end or start % 2 or size % 2 or start + size > len(raw):
            raise ValueError("Truncated localized metadata")
        raw[start : start + size].decode("utf-16-be")


def bindings(tag):
    """Parse complete dictionary records independently of the inspector."""
    count, stride = number(tag, 8), number(tag, 12)
    end = 16 + count * stride
    if (
        tag[:8] != b"dict" + bytes(4)
        or count > 512
        or stride not in (16, 24, 32)
        or end > len(tag)
    ):
        raise ValueError("Invalid metadata directory")
    result = {}
    for pos in range(16, end, stride):
        fields = []
        for i in range(0, stride, 8):
            start, size = unpack_from(">II", tag, pos + i)
            if i and not start and not size:
                fields.append("")
                continue
            if (
                start < end
                or start % 2
                or size % 2
                or start + size > len(tag)
                or size > 65536
            ):
                raise ValueError("Invalid metadata offsets")
            raw = tag[start : start + size]
            if i < 16:
                value = raw.decode("utf-16-be")
                if "\0" in value:
                    raise ValueError("Ambiguous metadata text")
                fields.append(value)
            else:
                validate_localized(raw)
        key, value = fields[:2]
        if not key or key in result:
            raise ValueError("Duplicate or missing metadata key")
        if key in ("EDID_md5", "EDID_model", "MAPPING_device_id") and (
            not value or len(value) > 1024
        ):
            raise ValueError("Invalid display identifier")
        result[key] = value
    return list(result.items())


def verify_mapping(d, tag):
    if not tag:
        return
    entries = bindings(tag)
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
    entries = bindings(tag) if b"meta" in p.tags else []
    identifiers = dict(entries)
    matches = [
        identifiers[k] == v
        for k, v in (("MAPPING_device_id", d.id), ("EDID_md5", d.edid))
        if k in identifiers and v
    ]
    if any(matches) and (
        not all(matches) or identifiers.get("EDID_model", d.model) != d.model
    ):
        raise ValueError("Conflicting display identifiers")
    try:
        verify_mapping(d, tag)
        return p.data
    except ValueError:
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
