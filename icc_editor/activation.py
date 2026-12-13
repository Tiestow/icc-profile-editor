"""One journaled default change under the preview writer lock."""

import hashlib
import json

from .presets import atomic, read_json
from .profile import Profile
from .system import check_output, installation_copy


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(d):
    return [d.key, d.path, d.vendor, d.model]


class Activation:
    def __init__(self, manager):
        self.manager = manager
        self.path = manager.state / "activation.json"

    def run(self, d, entry, data, approve, decide):
        m = self.manager
        if self.path.exists():
            raise RuntimeError("Recover the interrupted profile change first")
        current = m.current(d)
        if not current.default:
            raise RuntimeError("Choose a restorable default in GNOME Color first")
        old = current.default
        original = digest(Profile.open(old.file).data)
        if entry and current.associated(entry.path) != entry:
            raise RuntimeError("Profile association changed")
        p = Profile.open(entry.file) if entry else Profile(data)
        requested = p.data if entry else installation_copy(d, p)
        issues = check_output(p.base)
        if issues and not approve(issues):
            raise RuntimeError("Profile change cancelled")
        current = m.current(d)
        if current.default != old or digest(Profile.open(old.file).data) != original:
            raise RuntimeError("Original profile changed")
        record = {
            "identity": identity(d),
            "old": old.path,
            "original": original,
            "requested": digest(requested),
            "new": entry.path if entry else "",
        }

        def persist(candidate):
            record["new"] = candidate.path
            atomic(self.path, json.dumps(record).encode())

        atomic(self.path, json.dumps(record).encode(), exclusive=True)
        try:
            if entry:
                if (
                    current.associated(entry.path) != entry
                    or Profile.open(entry.file).data != requested
                ):
                    raise RuntimeError("Requested profile changed")
                m.assign(d, entry)
            else:
                entry = m.install(d, data, persist)
            self.verify(m.target(d), record)
            if decide():
                self.verify(m.target(d), record)
                self.path.unlink()
                return True
        except Exception:
            self.recover(d)
            raise
        self.recover(d)
        return False

    def verify(self, current, record):
        if (
            not current.default
            or (record["new"] and current.default_path != record["new"])
            or digest(Profile.open(current.default.file).data) != record["requested"]
        ):
            raise RuntimeError("Default changed externally")

    def recover(self, d):
        try:
            r = read_json(self.path)
            if r["identity"] != identity(d):
                raise RuntimeError("Select the original display")
            current = self.manager.target(d)
            old = current.associated(r["old"])
            if not old or digest(Profile.open(old.file).data) != r["original"]:
                raise RuntimeError("Original profile missing or changed")
            if current.default_path != old.path:
                self.verify(current, r)
                self.manager.activate(current, old)
            restored = self.manager.target(d)
            if (
                restored.default_path != old.path
                or digest(Profile.open(restored.default.file).data) != r["original"]
            ):
                raise RuntimeError("Previous default unconfirmed")
            self.path.unlink()
        except Exception as exc:
            raise RuntimeError(
                f"Restoration unverified. {exc} Check GNOME Color and use Recover changes."
            ) from exc
