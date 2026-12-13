from pathlib import Path
from struct import unpack_from

import numpy as np

from .curves import linear
from .lcms import validate

MAX_BYTES = 64 * 1024**2


def decode(tag):
    if len(tag) >= 18 and tag[:4] == b"vcgt":
        kind = int.from_bytes(tag[8:12], "big")
        if kind == 0:
            channels, n, width = unpack_from(">HHH", tag, 12)
            if (
                channels == 3
                and width in (1, 2)
                and n >= 2
                and len(tag) >= 18 + 3 * n * width
            ):
                samples = np.frombuffer(tag, ">u" + str(width), 3 * n, 18)
                return samples.reshape(3, n) / (256**width - 1)
        if kind == 1 and len(tag) >= 48:
            gamma, low, high = (
                np.frombuffer(tag, ">i4", 9, 12).reshape(3, 3).T / 65536
            )[:, :, None]
            if np.all((gamma > 0) & (low >= 0) & (high <= 1) & (high >= low)):
                return low + (high - low) * linear(1024) ** gamma
    raise ValueError("Unsupported or damaged VCGT table or formula")


def number(data, index):
    return int.from_bytes(data[index : index + 4], "big")


def title(tag):
    if tag[:4] == b"desc":
        return (
            tag[12 : 12 + number(tag, 8)][:512]
            .split(b"\0")[0]
            .decode("ascii", "replace")
        )
    if tag[:4] == b"mluc":
        start = number(tag, 24)
        return tag[start : start + min(1024, number(tag, 20))].decode(
            "utf-16-be", "replace"
        )
    return ""


def directory(data):
    count = number(data, 128)
    end = 132 + 12 * count
    if not 1 <= count <= 4096 or end > len(data):
        raise ValueError("Invalid ICC tag count")
    entries = {}
    blocks = {}
    for pos in range(132, end, 12):
        key, start, size = unpack_from(">4sII", data, pos)
        if (
            key in entries
            or start % 4
            or start < end
            or size < 8
            or start + size > len(data)
        ):
            raise ValueError("Invalid ICC tag directory")
        entries[key] = (start, size)
    for start, size in sorted(set(entries.values())):
        if start < end:
            raise ValueError("Overlapping ICC tags")
        end = start + size
        blocks[start, size] = data[start:end]
    return {k: blocks[v] for k, v in entries.items()}


class Profile:
    @classmethod
    def open(cls, path):
        path = Path(path)
        if not path.is_file():
            raise ValueError("Select a regular ICC file")
        with path.open("rb") as f:
            return cls(f.read(MAX_BYTES + 1), path)

    def __init__(self, data, path=None):
        if (
            not 132 <= len(data) <= MAX_BYTES
            or number(data, 0) != len(data)
            or data[36:40] != b"acsp"
        ):
            raise ValueError("Invalid ICC header or size (64 MiB limit)")
        if (
            data[8] not in (2, 4)
            or data[12:20] != b"mntrRGB "
            or data[20:24] not in (b"XYZ ", b"Lab ")
        ):
            raise ValueError("Only RGB monitor profiles in ICC v2 and v4 are supported")
        self.data = data
        self.path = path
        self.tags = directory(data)
        self.base = decode(self.tags[b"vcgt"]) if b"vcgt" in self.tags else linear()
        self.base.flags.writeable = False
        validate(data, self.tags)
        self.name = title(self.tags.get(b"desc", b"")) or "Untitled display"
