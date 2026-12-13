"""Install a per-user launcher bound to this Python environment."""

import sys
from pathlib import Path

from .presets import atomic, home


def install():
    python = sys.executable
    if any(c in python for c in '\n\r"\\$`%'):
        raise ValueError("Choose a simpler installation path")
    data = home().parent
    package = Path(__file__).parent
    name = "icc-profile-editor"
    desktop = (package / (name + ".desktop")).read_text()
    desktop = desktop.replace("Exec=" + name, f'Exec="{python}" -m icc_editor')
    atomic(
        data / "icons/hicolor/scalable/apps" / (name + ".svg"),
        (package / (name + ".svg")).read_bytes(),
    )
    atomic(data / "applications" / (name + ".desktop"), desktop.encode())
