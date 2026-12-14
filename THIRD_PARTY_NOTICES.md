# Third-party notices

ICC Profile Editor is distributed under the [MIT license](LICENSE).
That license covers project code and assets. Each dependency retains its own terms.

## Included materials

The editor wheel contains Python modules, the desktop entry, the application
icon and check mark SVGs, package metadata and notices. Toolbar icons come
from Qt's standard style at runtime. The application creates sRGB through
LittleCMS and generates test patterns locally. No external ICC profiles,
fonts or dependency binaries are shipped in the editor wheel or source archive.

The repository and source archive include adapted engineering guidance from
[Addy Osmani's agent-skills 0.6.18](https://github.com/addyosmani/agent-skills/tree/e997ac5b9a74eab332d5e9793bb38a38c8cfdd74).
Copyright (c) 2025 Addy Osmani. The [original MIT license](docs/engineering/LICENSE)
is retained. These materials are outside the installed application.

## Installed separately

The following versions identify the reviewed development environment.
Runtime requirements are in `pyproject.toml`.

| Component | Purpose and terms |
| --- | --- |
| [PySide6 Essentials](https://pypi.org/project/PySide6-Essentials/) 6.12.1 | Qt for Python bindings from The Qt Company. Package metadata offers LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only. |
| [Shiboken6](https://pypi.org/project/shiboken6/) 6.12.1 | Qt binding runtime installed with PySide6. Same three open-source alternatives. |
| [Qt 6](https://doc.qt.io/qt-6/licensing.html) | Native libraries and plugins supplied by the Qt dependency. Module-specific LGPL, GPL or commercial terms and [third-party notices](https://doc.qt.io/qt-6/licenses-used-in-qt.html) apply. |
| [NumPy](https://numpy.org/doc/stable/license.html) 2.5.5 | Numerical operations. NumPy Developers, BSD-3-Clause. See the installed distribution's licenses for additional code, including 0BSD, MIT, Zlib, CC0 and wheel-specific numerical libraries. |
| [dbus-next](https://github.com/altdesktop/python-dbus-next/blob/master/LICENSE) 0.2.3 | Python D-Bus client. Copyright (c) 2019 Tony Crisci, MIT. |
| [LittleCMS 2](https://github.com/mm2/Little-CMS/blob/master/LICENSE) | System color management library by Marti Maria Saguer, MIT. |

The reviewed Linux NumPy wheel also lists OpenBLAS (BSD-3-Clause),
LAPACK (BSD-3-Clause-Open-MPI) and libgfortran (GPL-3.0-or-later with
GCC-exception-3.1) in its installed LICENSE.txt.

GNOME Mutter and colord are external desktop services accessed over D-Bus.
The editor distributes neither service. Development tools in
`requirements-dev.txt` are separate from the application.

For redistribution of dependencies, review the exact packages, native
libraries and plugins included. Retain their license texts and notices
and meet applicable source and relinking requirements.
