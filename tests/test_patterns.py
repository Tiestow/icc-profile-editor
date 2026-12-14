import numpy as np

from icc_editor.patterns import PATTERNS, pattern


def test_patterns():
    assert len(PATTERNS) >= 9
    for name in PATTERNS:
        pixels = pattern(name)
        assert pixels.dtype == np.uint8 and pixels.shape[-1] == 3
    gray = pattern("Grayscale")
    assert gray[0, :, 0].tolist() == list(range(256))
    assert pattern("White point").min() == 255
    assert pattern("White clipping").max() == 255


def test_six_axis():
    from icc_editor.effects import transform

    rgb = pattern("Primaries and secondaries")
    red = transform(rgb, {"Red": (120, 100)})
    assert red[0, 0].tolist() == [0, 255, 0]
    np.testing.assert_array_equal(red[1], rgb[1])
    gray = transform(rgb, {"Global": (0, 0)})
    assert np.all(gray == 255)
