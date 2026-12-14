import numpy as np
import pytest

from icc_editor.curves import adjust, diagnostics, linear


def test_blue_85():
    base = linear()
    result = adjust(base, {"blue_gain": 85})
    np.testing.assert_array_equal(result[:2], base[:2])
    np.testing.assert_allclose(result[2], base[2] * 0.85)
    assert base[2, -1] == 1


def test_compose():
    base = linear(5) ** 2
    np.testing.assert_array_equal(adjust(base, {}), base)
    values = adjust(
        base, dict(gamma=2, green_gamma=0.5, brightness=50, contrast=50, lift=5)
    )
    assert values[1, 2] == pytest.approx(0.2125)
    assert values[0, 2] == pytest.approx(0.275)
    assert adjust(linear(), dict(temperature=3000))[2, -1] < 1


@pytest.mark.parametrize(
    "values",
    [
        {"gamma": 0},
        {"red_gain": 101},
        {"bad": 1},
        {"lift": float("nan")},
        {"temperature": 500},
    ],
)
def test_invalid(values):
    with pytest.raises(ValueError):
        adjust(linear(), values)


def test_diagnostics():
    bad = adjust(linear(), {"contrast": 150})
    bad[0, 100] = 1
    msg = diagnostics(bad)
    assert "clipped" in msg and "decreasing" in msg and "levels" in msg
    assert diagnostics(linear()) == ""
