"""Typed D-Bus operations. Each instance belongs to a single worker thread."""

import asyncio
import os

from dbus_next import BusType, Message, MessageType
from dbus_next.aio import MessageBus

from .system import Device, Entry

COLOR = "org.freedesktop.ColorManager"
ROOT = "/org/freedesktop/ColorManager"
MUTTER = "org.gnome.Mutter.DisplayConfig"


class Bus:
    def __init__(self):
        self.runner = asyncio.Runner()
        self.connections = {}

    async def request(self, dest, path, iface, method, sig, body):
        kind = BusType.SESSION if dest == MUTTER else BusType.SYSTEM
        if kind not in self.connections or not self.connections[kind].connected:
            self.connections[kind] = await MessageBus(bus_type=kind).connect()
        response = await self.connections[kind].call(
            Message(
                destination=dest,
                path=path,
                interface=iface,
                member=method,
                signature=sig,
                body=list(body),
            )
        )
        if response.message_type == MessageType.ERROR:
            if method == "FindProfileByFilename" and response.error_name.endswith(
                "NotFound"
            ):
                return []
            raise RuntimeError(
                f"{method} failed · {response.error_name} {response.body[0] if response.body else ''}"
            )
        return response.body

    def call(self, path, iface, method, sig="", *body):
        dest = MUTTER if iface == MUTTER else COLOR
        return self.runner.run(
            asyncio.wait_for(self.request(dest, path, iface, method, sig, body), 3)
        )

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

    def lookup(self, file):
        paths = self.call(ROOT, COLOR, "FindProfileByFilename", "s", file)
        if not paths:
            return None
        entry = self.profile(paths[0])
        if entry.file != file:
            raise RuntimeError("Unexpected colord filename")
        return entry

    def scan(self):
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
                )
            )
        return devices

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
