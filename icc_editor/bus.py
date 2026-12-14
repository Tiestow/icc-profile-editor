"""Typed D-Bus operations. Each instance belongs to a single worker thread."""

import asyncio
import hashlib
import os
import re
from functools import lru_cache
from pathlib import Path
from queue import SimpleQueue
from struct import iter_unpack
from threading import Event, Thread
from time import monotonic

from dbus_next import BusType, Message, MessageType
from dbus_next.aio import MessageBus

from .files import regular
from .profile import MAX_BYTES, number, title
from .system import Device, Entry

COLOR = "org.freedesktop.ColorManager"
ROOT = "/org/freedesktop/ColorManager"
MUTTER = "org.gnome.Mutter.DisplayConfig"


@lru_cache(maxsize=512)
def embedded_description(path, mtime, size):
    # colord can normalize or override Title. Cache only the decoded name.
    with regular(path) as source:
        header = source.read(132)
        count = number(header, 128)
        if not 1 <= count <= 4096 or os.fstat(source.fileno()).st_size != size:
            return ""
        table = source.read(12 * count)
        if len(table) != 12 * count:
            return ""
        for key, start, length in iter_unpack(">4sII", table):
            if key != b"desc" or start < 132 + len(table) or start + length > size:
                continue
            source.seek(start)
            prefix = source.read(min(length, 524))
            if prefix[:4] == b"mluc" and len(prefix) >= 28:
                offset = number(prefix, 24)
                n = min(1024, number(prefix, 20))
                if offset + n <= length:
                    source.seek(start + offset)
                    return source.read(n).decode("utf-16-be", "replace")
                return ""
            return title(prefix)
    return ""


class Bus:
    def __init__(self):
        self.runner = asyncio.Runner()
        self.connections = {}
        self.deadline = None
        self.cancel = None

    def remaining(self):
        if self.cancel and self.cancel.is_set():
            raise InterruptedError("Discovery cancelled")
        left = self.deadline - monotonic() if self.deadline else 3
        if left <= 0:
            raise TimeoutError("Display discovery timed out")
        return min(3, left)

    def discover(self, cancel, operation=None):
        self.cancel = cancel
        try:
            self.remaining()
            return self.limited(operation or self.scan, 3)
        finally:
            self.cancel = None

    def start_catalog(self):
        return CatalogWatcher()

    async def request(self, dest, path, iface, method, sig, body, fds=()):
        kind = BusType.SESSION if dest == MUTTER else BusType.SYSTEM
        if kind not in self.connections or not self.connections[kind].connected:
            self.connections[kind] = await MessageBus(
                bus_type=kind, negotiate_unix_fd=kind == BusType.SYSTEM
            ).connect()
        response = await self.connections[kind].call(
            Message(
                destination=dest,
                path=path,
                interface=iface,
                member=method,
                signature=sig,
                body=list(body),
                unix_fds=list(fds),
            )
        )
        if response.message_type == MessageType.ERROR:
            if method in (
                "FindProfileByFilename",
                "FindProfileById",
            ) and response.error_name.endswith("NotFound"):
                return []
            raise RuntimeError(f"{method} failed · {response.error_name}")
        return response.body

    async def optional(self, request):
        # Only interrupt reads. A timed-out write may still reach the service.
        task = asyncio.create_task(request)
        try:
            while not task.done():
                self.remaining()
                await asyncio.wait((task,), timeout=0.05)
            return task.result()
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    def call(self, path, iface, method, sig="", *body, fds=()):
        dest = MUTTER if iface == MUTTER else COLOR
        timeout = self.remaining()
        request = self.request(dest, path, iface, method, sig, body, fds)
        if self.cancel is not None:
            request = self.optional(request)
        return self.runner.run(asyncio.wait_for(request, timeout))

    def mutter(self, method, sig="", *body):
        return self.call("/org/gnome/Mutter/DisplayConfig", MUTTER, method, sig, *body)

    def properties(self, path, kind):
        values = self.call(
            path, "org.freedesktop.DBus.Properties", "GetAll", "s", COLOR + "." + kind
        )[0]
        return {k: v.value for k, v in values.items()}

    def profile(self, path):
        v = self.properties(path, "Profile")
        return Entry(path, v.get("Title") or v["ProfileId"], v.get("Filename", ""))

    def limited(self, fn, seconds):
        previous = self.deadline
        self.deadline = min(previous or float("inf"), monotonic() + seconds)
        try:
            return fn()
        finally:
            self.deadline = previous

    def catalog(self):
        return self.limited(self._catalog, 5)

    def _catalog(self):
        # Include unassigned profiles and profiles on other displays.
        paths = self.call(ROOT, COLOR, "GetProfiles")[0]
        entries = []
        for path in paths:
            self.remaining()
            entries.append(self.profile(path))
        return entries

    def descriptions(self):
        entries = self.catalog()
        aliases = []
        for entry in entries:
            self.remaining()
            path = Path(entry.file)
            try:
                if not path.is_absolute() or path.is_symlink() or not path.is_file():
                    continue
                stat = path.stat()
                if 132 <= stat.st_size <= MAX_BYTES:
                    name = embedded_description(path, stat.st_mtime_ns, stat.st_size)
                    if name and name != entry.name:
                        aliases.append(Entry(entry.path, name, entry.file))
            except (OSError, ValueError):
                continue
        return entries + aliases

    def lookup(self, file):
        paths = self.call(ROOT, COLOR, "FindProfileByFilename", "s", file)
        if not paths:
            return None
        entry = self.profile(paths[0])
        if entry.file != file:
            raise RuntimeError("Unexpected colord filename")
        return entry

    @staticmethod
    def checksum(data):
        return hashlib.md5(data, usedforsecurity=False).hexdigest()

    def by_content_id(self, data, folder):
        checksum = self.checksum(data)
        identifier = "icc-" + checksum
        paths = self.call(ROOT, COLOR, "FindProfileById", "s", identifier)
        if not paths:
            return None
        values = self.properties(paths[0], "Profile")
        filename = Path(values.get("Filename", ""))
        recorded = values.get("Metadata", {}).get("FILE_checksum")
        if (
            values.get("ProfileId") != identifier
            or values.get("Owner") != os.getuid()
            or recorded not in (None, checksum)
            or not filename.is_absolute()
        ):
            raise RuntimeError(
                "The existing colord registration could not be verified for this account. "
                "Check GNOME Color or use a different export description."
            )
        if filename.parent == folder and re.fullmatch(
            r"tmp[a-z0-9_]{8}", filename.name
        ):
            try:
                filename.lstat()
            except FileNotFoundError as exc:
                raise RuntimeError(
                    "colord still references a missing temporary ICC file. No registration was removed. Save your work, sign out of GNOME and sign back in, then check Color and retry Apply. If the conflict persists, export with a different description and import that copy."
                ) from exc
        return Entry(paths[0], values.get("Title") or identifier, str(filename))

    def register(self, path, data):
        checksum = self.checksum(data)
        with regular(path) as source:
            if source.read(len(data) + 1) != data:
                raise RuntimeError("Installed ICC file changed")
            source.seek(0)
            self.call(
                ROOT,
                COLOR,
                "CreateProfileWithFd",
                "ssha{ss}",
                "icc-" + checksum,
                "normal",
                0,
                {"Filename": str(path), "FILE_checksum": checksum},
                fds=[source.fileno()],
            )

    def scan(self):
        return self.limited(self._scan, 3)

    def _scan(self):
        logical = self.mutter("GetCurrentState")[2]
        active = [m for group in logical if len(group[5]) == 1 for m in group[5]]
        devices = []
        for path in self.call(ROOT, COLOR, "GetDevicesByKind", "s", "display")[0]:
            v = self.properties(path, "Device")
            if v.get("Owner") not in (0, os.getuid()):
                continue
            meta = v.get("Metadata", {})
            port = meta.get("XRANDR_name", "")
            model = v.get("Model", "")
            serial = v.get("Serial", "")
            matches = [
                m for m in active if m[0] == port and m[2] == model and m[3] == serial
            ]
            enabled = bool(
                len(matches) == 1
                and v["Enabled"]
                and not v.get("ProfilingInhibitors")
                and v.get("Colorspace") == "rgb"
            )
            profiles = tuple(self.profile(p) for p in v["Profiles"])
            default = ""
            if profiles and enabled:
                default = self.call(
                    path, COLOR + ".Device", "GetProfileForQualifiers", "as", ["*"]
                )[0]
                if default not in v["Profiles"]:
                    raise RuntimeError(
                        "Profile associations changed during discovery. Refresh displays."
                    )
            devices.append(
                Device(
                    path,
                    v["DeviceId"],
                    port,
                    v.get("Vendor", ""),
                    model,
                    serial,
                    enabled,
                    profiles,
                    meta.get("OutputEdidMd5", ""),
                    default,
                )
            )
        return devices

    def relation(self, d, path):
        return self.call(d.path, COLOR + ".Device", "GetProfileRelation", "o", path)[0]

    def device_call(self, d, method, *args):
        self.call(
            d.path,
            COLOR + ".Device",
            method,
            "so" if method == "AddProfile" else "o",
            *args,
        )

    def close(self):
        for bus in self.connections.values():
            bus.disconnect()
        self.runner.close()

    def gamma(self, d):
        serial, _, outputs, *_ = self.mutter("GetResources")
        matches = [
            o
            for o in outputs
            if o[4] == d.connector
            and o[2] >= 0
            and o[-1].get("product")
            and o[-1]["product"].value == d.model
            and o[-1].get("serial")
            and o[-1]["serial"].value == d.serial
        ]
        if len(matches) != 1 or sum(o[2] == matches[0][2] for o in outputs) != 1:
            raise RuntimeError("No unique active gamma controller")
        target = (serial, matches[0][2])
        ramps = self.mutter("GetCrtcGamma", "uu", *target)
        if (
            len(ramps) != 3
            or len(ramps[0]) < 2
            or any(len(r) != len(ramps[0]) for r in ramps)
        ):
            raise RuntimeError("This output has no readable RGB ramps")
        return target, ramps

    def set_gamma(self, target, ramps):
        self.mutter("SetCrtcGamma", "uuaqaqaq", *target, *ramps)


class CatalogWatcher:
    """Optional reads use their own connection and never queue ahead of rollback."""

    def __init__(self):
        self.stop = Event()
        self.results = SimpleQueue()
        Thread(target=self.run, daemon=True, name="ICC catalogue").start()

    def run(self):
        bus = Bus()
        bus.cancel = self.stop
        dirty = Event()

        def changed(msg):
            if (
                msg.message_type == MessageType.SIGNAL
                and msg.interface == COLOR
                and msg.member
                in ("ProfileAdded", "ProfileRemoved", "ProfileChanged", "Changed")
            ):
                dirty.set()

        subscribed = None
        due = 0
        try:
            while not self.stop.is_set():
                if monotonic() >= due or dirty.is_set():
                    dirty.clear()
                    try:
                        connection = bus.connections.get(BusType.SYSTEM)
                        if (
                            connection is None
                            or connection != subscribed
                            or not connection.connected
                        ):
                            try:
                                bus.runner.run(
                                    asyncio.wait_for(
                                        bus.request(
                                            "org.freedesktop.DBus",
                                            "/org/freedesktop/DBus",
                                            "org.freedesktop.DBus",
                                            "AddMatch",
                                            "s",
                                            [
                                                f"type='signal',sender='{COLOR}',interface='{COLOR}'"
                                            ],
                                            (),
                                        ),
                                        2,
                                    )
                                )
                                subscribed = bus.connections[BusType.SYSTEM]
                                subscribed.add_message_handler(changed)
                            except (OSError, RuntimeError):
                                pass
                        self.results.put(bus.limited(bus.descriptions, 6))
                        due = monotonic() + 120
                    except Exception:
                        # Keep the last complete snapshot during service restarts.
                        due = monotonic() + 30
                bus.runner.run(asyncio.sleep(0.5))
        finally:
            bus.close()
