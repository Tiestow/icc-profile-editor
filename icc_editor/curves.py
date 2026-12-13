"""Float64 RGB ramps with one row per channel."""

import numpy as np

RGB = ("red", "green", "blue")
# minimum, maximum, default, step
LIMITS = {
    "brightness": (0, 100, 100, 0.1),
    "contrast": (50, 150, 100, 0.1),
    "lift": (-10, 10, 0, 0.1),
    "gamma": (0.5, 2, 1, 0.01),
    "temperature": (3000, 10000, 0, 50),
    **{c + "_gain": (0, 100, 100, 0.1) for c in RGB},
    **{c + "_gamma": (0.5, 2, 1, 0.01) for c in RGB},
}
DEFAULTS = {k: v[2] for k, v in LIMITS.items()}


def settings(values):
    if not isinstance(values, dict) or values.keys() - LIMITS.keys():
        raise ValueError("Unknown adjustment")
    for key, value in values.items():
        low, high, default, _ = LIMITS[key]
        if type(value) not in (int, float) or not (
            value == default or low <= value <= high
        ):
            raise ValueError(f"Invalid {key}")
    return DEFAULTS | values


def linear(size=256):
    return np.tile(np.linspace(0, 1, size), (3, 1))


def tint(k):
    # Approximate visual warmth relative to a nominal 6500 K white.
    if not k:
        return np.ones(3)
    return np.array(
        [
            np.interp(k, [3000, 4500, 6500, 8000, 10000], row)
            for row in [
                (1, 1, 1, 0.87, 0.79),
                (0.7, 0.85, 1, 0.91, 0.86),
                (0.43, 0.73, 1, 1, 1),
            ]
        ]
    )


def adjust(base, values):
    s = settings(values)
    if s == DEFAULTS:
        return base.copy()
    power = np.array([1 / (s["gamma"] * s[c + "_gamma"]) for c in RGB])
    gain = tint(s["temperature"]) * [s[c + "_gain"] / 100 for c in RGB]
    contrast = s["contrast"] / 100
    y = base ** power[:, None] * contrast + (1 - contrast) / 2 + s["lift"] / 100
    return np.clip(y * gain[:, None] * (s["brightness"] / 100), 0, 1)


def diagnostics(curves):
    warnings = []
    for c, row in zip("RGB", curves):
        delta = np.diff(row)
        issues = []
        if np.any(delta < 0):
            issues.append("decreasing")
        for value, label in [(0, "black"), (1, "white")]:
            if (row == value).sum() > 1:
                issues.append(label + " clipped")
        levels = np.unique(
            np.rint(
                np.interp(np.linspace(0, 1, 256), np.linspace(0, 1, len(row)), row)
                * 255
            )
        ).size
        if levels < 256:
            issues.append(f"{levels}/256 levels")
        if issues:
            warnings.append(c + "  " + ", ".join(issues))
    return "\n".join(warnings)
