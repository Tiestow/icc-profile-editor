"""A single temporary gamma override. No colord registration during preview."""

import fcntl
import hashlib
import json

import numpy as np

from .presets import atomic, home, read_json
from .system import Manager, check_output


def fingerprint(ramps):
    return hashlib.sha256(np.asarray(ramps, dtype=">u2").tobytes()).hexdigest()


class Preview:
    def __init__(self, api, state=None):
        self.api = api
        self.path = (state or home("state")) / "preview.json"
        self.lock = None
        self.device = None

    def pending(self):
        return self.path.exists()

    def acquire(self):
        if self.lock:
            return
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        handle = self.path.with_suffix(".lock").open("a")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            handle.close()
            raise RuntimeError("Another instance is previewing") from e
        self.lock = handle

    def release(self):
        self.device = None
        if self.lock:
            self.lock.close()
        self.lock = None

    def exclusive(self, action):
        self.acquire()
        try:
            if self.pending():
                raise RuntimeError(
                    "Recover the interrupted preview before changing profiles."
                )
            return action()
        finally:
            self.release()

    def snapshot(self, d):
        Manager(self.api).current(d)
        return self.api.gamma(d)

    def check(self):
        if self.device:
            _, ramps = self.snapshot(self.device)
            if fingerprint(ramps) not in read_json(self.path)["allowed"]:
                raise RuntimeError("Gamma changed outside this editor")

    def update(self, d, curves, cancelled=lambda: False):
        check_output(curves)
        if cancelled():
            return
        self.acquire()
        try:
            if self.pending() and self.device != d:
                raise RuntimeError(
                    "Use Recover preview before starting another preview"
                )
            target, old = self.snapshot(d)
            if self.device:
                record = read_json(self.path)
                if fingerprint(old) not in record["allowed"]:
                    raise RuntimeError("Gamma changed outside this editor")
            else:
                check_output(np.asarray(old) / 65535)
                record = {
                    "device": d.key,
                    "identity": [d.vendor, d.model],
                    "profile": [p.path for p in d.profiles[:1]],
                    "original": old,
                }
            n = len(old[0])
            ramps = [
                np.rint(
                    np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(c)), c)
                    * 65535
                )
                .astype(int)
                .tolist()
                for c in curves
            ]
            if cancelled():
                if not self.device:
                    self.release()
                return
            record["allowed"] = [fingerprint(old), fingerprint(ramps)]
            atomic(self.path, json.dumps(record).encode())
            self.device = d
            if self.snapshot(d) != (target, old):
                raise RuntimeError("Gamma or controller changed before preview")
            if cancelled():
                return
            self.api.set_gamma(target, ramps)
            if self.snapshot(d) != (target, ramps):
                raise RuntimeError("Mutter did not confirm the requested gamma ramp")
            record["allowed"] = [fingerprint(ramps)]
            atomic(self.path, json.dumps(record).encode())
        except Exception:
            if not self.device:
                self.release()
            raise

    def cancel(self):
        if self.device:
            self.recover(self.device)

    def recover(self, d):
        self.acquire()
        try:
            if not self.pending():
                raise RuntimeError(
                    "Preview recovery record is missing. Check GNOME Color."
                )
            record = read_json(self.path)
            if (
                not isinstance(record, dict)
                or not {"original", "profile", "device", "allowed"} <= record.keys()
                or not isinstance(record["allowed"], list)
                or not isinstance(record["original"], list)
            ):
                raise ValueError(
                    "Damaged preview recovery record. Verify output in GNOME Color."
                )
            if (
                record.get("identity", [d.vendor, d.model]) != [d.vendor, d.model]
                or record["device"] != d.key
                or record["profile"] != [p.path for p in d.profiles[:1]]
            ):
                raise RuntimeError(
                    "Select the original display and default profile for recovery"
                )
            target, current = self.snapshot(d)
            old = record["original"]
            if current != old:
                if fingerprint(current) not in record["allowed"]:
                    raise RuntimeError(
                        "Gamma changed externally. Recovery stopped to preserve it."
                    )
                if len(old) != 3 or any(
                    not isinstance(c, list)
                    or len(c) != len(current[0])
                    or any(type(v) is not int or not 0 <= v <= 65535 for v in c)
                    for c in old
                ):
                    raise ValueError("Incompatible recovery data")
                check_output(np.asarray(old) / 65535)
                if self.snapshot(d) != (target, current):
                    raise RuntimeError("Controller or gamma changed before restoration")
                self.api.set_gamma(target, old)
                if self.snapshot(d) != (target, old):
                    raise RuntimeError("Could not verify gamma restoration")
            self.path.unlink()
        finally:
            self.release()
