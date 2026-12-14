from struct import unpack_from

import numpy as np

from .profile import number, title


def metadata(tag):
    if tag[:4] != b"dict":
        return
    stride = number(tag, 12)
    if stride not in (16, 24, 32):
        return
    for i in range(min(512, number(tag, 8))):
        pos = 16 + i * stride
        if pos + 16 > len(tag):
            break
        pair = []
        for offset in (pos, pos + 8):
            start, size = unpack_from(">II", tag, offset)
            pair.append(
                tag[start : start + min(size, 2048)].decode("utf-16-be", "replace")
            )
        yield tuple(pair)


def response(tag):
    n = number(tag, 8)
    if tag[:4] == b"curv":
        if n == 0:
            return "Linear"
        if n == 1:
            return (
                f"Gamma {number(tag, 12) / 256:.4f}"
                if len(tag) == 14
                else f"Gamma {int.from_bytes(tag[12:14], 'big') / 256:.4f}"
            )
        if len(tag) >= 12 + 2 * n:
            samples = np.frombuffer(tag, ">u2", n, 12)
            return f"{n} samples · quartiles " + "  ".join(
                f"{samples[i * (n - 1) // 4] / 65535:.4f}" for i in range(5)
            )
    if tag[:4] == b"para":
        return f"Function {n >> 16} · " + "  ".join(
            f"{x / 65536:.4f}"
            for x in np.frombuffer(tag, ">i4", min(7, (len(tag) - 12) // 4), 12)
        )
    return "Unavailable"


def report(p):
    d, t = p.data, p.tags

    def device(k, start):
        return (
            title(t.get(k, b""))
            or d[start : start + 4].strip(b"\0 ").decode("ascii", "replace")
            or "Unknown"
        )

    lines = [
        p.name,
        str(p.path or "New sRGB profile"),
        f"{len(d):,} bytes",
        f"ICC {d[8]}.{d[9] >> 4}.{d[9] & 15}   ·   Display (mntr)   ·   RGB → {d[20:24].decode()}",
        "Manufacturer   " + device(b"dmnd", 48),
        "Model   " + device(b"dmdd", 52),
        "Profile ID   " + (d[84:100].hex() if any(d[84:100]) else "Unset"),
        "",
        "Characterization · XYZ",
    ]
    for k, name in zip(
        (b"wtpt", b"rXYZ", b"gXYZ", b"bXYZ"), ("White", "Red", "Green", "Blue")
    ):
        tag = t.get(k, b"")
        lines.append(
            name
            + "   "
            + (
                "  ".join(f"{v / 65536:.5f}" for v in unpack_from(">iii", tag, 8))
                if len(tag) >= 20
                else "Unavailable"
            )
        )
    lines.extend(["", "Tone response (TRC)"])
    for c in "rgb":
        lines.append(c.upper() + "   " + response(t.get((c + "TRC").encode(), b"")))
    lines.extend(
        [
            "",
            "VCGT   "
            + (
                f"{p.base.shape[1]} samples per channel"
                if b"vcgt" in t
                else "Absent · linear baseline"
            ),
            "",
            "Tags",
            "  ".join(k.decode("ascii", "replace") for k in t),
            "",
            "Metadata",
            *("  ".join(pair) for pair in metadata(t.get(b"meta", b""))),
        ]
    )
    return "\n".join(lines)
