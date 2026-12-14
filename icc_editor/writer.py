import hashlib
from pathlib import Path
from struct import pack, pack_into

import numpy as np

from .curves import adjust, linear
from .profile import Profile


def description(version, name):
    if not name.strip() or len(name) > 200 or not name.isprintable():
        raise ValueError("Use a printable description of 1–200 characters")
    if version == 2:
        if not name.isascii():
            raise ValueError("Use an ASCII name for ICC v2")
        raw = name.encode() + b"\0"
        return pack(">4sII", b"desc", 0, len(raw)) + raw + bytes(78)
    raw = name.encode("utf-16-be")
    return pack(">4sIII4sII", b"mluc", 0, 1, 12, b"enUS", len(raw), 28) + raw


def rebuild(header, tags):
    out = bytearray(header[:128] + pack(">I", len(tags)) + bytes(12 * len(tags)))
    blocks = {}
    for i, (key, data) in enumerate(tags.items()):
        if id(data) not in blocks:
            blocks[id(data)] = len(out)
            out.extend(data)
            out.extend(bytes(-len(out) % 4))
        pack_into(">4sII", out, 132 + 12 * i, key, blocks[id(data)], len(data))
    pack_into(">I", out, 0, len(out))
    out[84:100] = bytes(16)
    if out[8] == 4:
        digest = out.copy()
        digest[44:48] = digest[64:68] = bytes(4)
        out[84:100] = hashlib.md5(digest, usedforsecurity=False).digest()
    return bytes(out)


def render(profile, name, values, reset=False):
    tags = profile.tags.copy()
    tags[b"desc"] = description(profile.data[8], name)
    curves = adjust(linear(profile.base.shape[1]) if reset else profile.base, values)
    if reset or b"vcgt" not in tags or not np.array_equal(curves, profile.base):
        tags[b"vcgt"] = (
            pack(">4sIIHHH", b"vcgt", 0, 0, 3, curves.shape[1], 2)
            + np.rint(curves * 65535).astype(">u2").tobytes()
        )
    data = rebuild(profile.data, tags)
    Profile(data)
    return data


def export(path, data):
    if Path(path).suffix.lower() not in (".icc", ".icm"):
        raise ValueError("Use .icc or .icm")
    from .system import publish_icc

    publish_icc(Path(path), data)
