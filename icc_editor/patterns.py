"""Small untagged RGB rasters for pixel-aligned, nearest-neighbor display."""

import numpy as np

PATTERNS = (
    "White point",
    "Neutral gray",
    "Grayscale",
    "RGB gradients",
    "Black level",
    "White clipping",
    "Shadow detail",
    "Primaries and secondaries",
    "Color patches",
)


def pattern(name):
    if name == "RGB gradients":
        return (
            np.eye(3, dtype=np.uint8)[:, None, :]
            * np.arange(256, dtype=np.uint8)[None, :, None]
        )
    if name == "Primaries and secondaries":
        return np.array(
            [
                [[255, 0, 0], [0, 255, 0], [0, 0, 255]],
                [[0, 255, 255], [255, 0, 255], [255, 255, 0]],
            ],
            dtype=np.uint8,
        )
    if name == "Color patches":
        # Illustrative swatches without reference measurements.
        return np.array(
            [
                [
                    [102, 68, 52],
                    [210, 160, 130],
                    [89, 120, 159],
                    [78, 104, 61],
                    [135, 136, 186],
                    [90, 184, 164],
                ],
                [
                    [220, 116, 43],
                    [74, 87, 176],
                    [199, 69, 87],
                    [94, 60, 106],
                    [155, 190, 61],
                    [238, 164, 50],
                ],
                [
                    [41, 57, 155],
                    [67, 154, 77],
                    [188, 50, 53],
                    [246, 211, 37],
                    [190, 68, 148],
                    [17, 149, 173],
                ],
                [[v] * 3 for v in (247, 200, 163, 120, 80, 40)],
            ],
            dtype=np.uint8,
        )
    values = {
        "White point": [255],
        "Neutral gray": [128],
        "Grayscale": range(256),
        "Black level": range(16),
        "White clipping": range(240, 256),
        "Shadow detail": range(0, 65, 4),
    }[name]
    return np.repeat(np.array(values, dtype=np.uint8)[None, :, None], 3, axis=2)
