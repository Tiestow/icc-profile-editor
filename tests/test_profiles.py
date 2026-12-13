import hashlib
from struct import pack

import numpy as np
import pytest

from icc_editor.lcms import srgb
from icc_editor.profile import Profile, decode
from icc_editor.writer import export, render


@pytest.mark.parametrize("version", [2, 4])
def test_export(version, tmp_path):
    p = Profile(srgb(version))
    assert p.data[8] == version and b"vcgt" not in p.tags
    path = tmp_path / "blue.icm"
    export(path, render(p, "Warm", {"blue_gain": 85}))
    q = Profile(path.read_bytes())
    assert q.name == "Warm"
    np.testing.assert_allclose(q.base[2], p.base[2] * 0.85, atol=1 / 65535)
    for k, v in p.tags.items():
        if k != b"desc":
            assert q.tags[k] == v
    neutral = Profile(render(q, "Copy", {}))
    assert neutral.tags[b"vcgt"] == q.tags[b"vcgt"]
    assert Profile(render(q, "Reset", {}, True)).base[2, -1] == 1
    assert Profile(render(q, "Further", {"blue_gain": 50})).base[
        2, -1
    ] == pytest.approx(0.425, abs=0.00002)
    d = bytearray(q.data)
    for a, b in [(44, 48), (64, 68), (84, 100)]:
        d[a:b] = bytes(b - a)
    assert q.data[84:100] == (hashlib.md5(d).digest() if version == 4 else bytes(16))
    with pytest.raises(FileExistsError):
        export(path, p.data)
    assert path.read_bytes() == q.data


@pytest.mark.parametrize(
    "i,v", [(0, 0), (8, 0), (36, 0), (128, 9999), (136, 133), (140, 99999)]
)
def test_bad(i, v):
    d = bytearray(srgb())
    d[i : i + 4] = pack(">I", v)
    with pytest.raises(ValueError):
        Profile(bytes(d))


def test_vcgt_formats():
    head = b"vcgt" + bytes(4)
    for tail in (b"", bytes(14), pack(">IHHH", 0, 3, 256, 2)):
        with pytest.raises(ValueError):
            decode(head + tail)
    assert (
        decode(head + pack(">IHHH", 0, 3, 2, 1) + b"\0\xff" * 3).tolist()
        == [[0, 1]] * 3
    )
    formula = head + pack(">I", 1) + pack(">iii", 131072, 0, 65536) * 3
    assert decode(formula)[0, 1] == pytest.approx(
        (1 / (decode(formula).shape[1] - 1)) ** 2
    )


@pytest.mark.parametrize("formula", [True, False])
def test_original_encoding(formula):
    from icc_editor.writer import rebuild

    p = Profile(srgb())
    tail = (
        pack(">I", 1) + pack(">iii", 131072, 0, 65536) * 3
        if formula
        else pack(">IHHH", 0, 3, 256, 1) + bytes(range(256)) * 3
    )
    tag = b"vcgt" + bytes(4) + tail
    source = Profile(rebuild(p.data, p.tags | {b"vcgt": tag}))
    assert Profile(render(source, "Test", {})).tags[b"vcgt"] == tag
    assert Profile(render(source, "Blue", {"blue_gain": 85})).base[
        2, -1
    ] == pytest.approx(0.85, abs=0.00001)


def test_invalid_files(tmp_path):
    p = tmp_path / "broken.icc"
    p.write_bytes(b"acsp")
    with pytest.raises(ValueError):
        Profile.open(p)
    with pytest.raises(ValueError):
        export(tmp_path / "file.txt", b"irrelevant")
