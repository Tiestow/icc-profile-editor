"""HSV effects for preview rasters only."""

import colorsys

import numpy as np

AXES = ("Red", "Yellow", "Green", "Cyan", "Blue", "Magenta")


def transform(pixels, settings):
    if not settings:
        return pixels
    hue, saturation = settings.get("Global", (0, 100))
    result = np.empty_like(pixels)
    for i, rgb in enumerate(pixels.reshape(-1, 3)):
        h, s, v = colorsys.rgb_to_hsv(*(rgb / 255))
        sector = int(h * 6)
        t = h * 6 - sector
        a, b = settings.get(AXES[sector % 6], (0, 100))
        c, d = settings.get(AXES[(sector + 1) % 6], (0, 100))
        h = (h + (hue + a * (1 - t) + c * t) / 360) % 1
        s = min(1, s * saturation * (b * (1 - t) + d * t) / 10000)
        result.reshape(-1, 3)[i] = np.rint(np.array(colorsys.hsv_to_rgb(h, s, v)) * 255)
    return result
