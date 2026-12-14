# <img src="icc_editor/icc-profile-editor.svg" width="40" alt=""> ICC Profile Editor

[![Desktop checks](https://github.com/Tiestow/icc-profile-editor/actions/workflows/ci.yml/badge.svg)](https://github.com/Tiestow/icc-profile-editor/actions/workflows/ci.yml)
[![License MIT](https://img.shields.io/github/license/Tiestow/icc-profile-editor)](LICENSE)

Match two Linux monitors by eye. If a white page looks blue on one screen or
shadows disappear when you move a window, compare the same patterns side by
side, adjust RGB curves and save a new ICC profile. Your original stays intact.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/workbench-dark.png">
  <img src="docs/screenshots/workbench-light.png" alt="Offline sRGB workbench with brightness, contrast, black lift, gamma and temperature controls beside the original and edited RGB curves">
</picture>

[Light workbench](docs/screenshots/workbench-light.png) ·
[Dark workbench](docs/screenshots/workbench-dark.png) ·
[Curve comparison and patterns](docs/screenshots/README.md) ·
[Timed confirmation](docs/screenshots/README.md#timed-confirmation)

**Visual matching** uses your judgment and a reference screen. Instrument-based
calibration measures the display and adjusts it toward a target.
Characterization describes how the display reproduces color so color-managed
applications can convert colors correctly. This editor changes calibration
curves and preserves the source characterization. It cannot measure accuracy
or replace a colorimeter or spectrophotometer.

## Install on Linux

Offline editing works on Linux with Python 3.11 or newer, Qt 6 runtime
libraries and LittleCMS 2. Ubuntu GNOME Wayland is the primary tested
environment for display changes. For a repository install with Git and
Python venv support, run as your desktop user.

```sh
git clone https://github.com/Tiestow/icc-profile-editor.git
cd icc-profile-editor
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
icc-profile-editor
```

See [system packages, GitHub Releases wheels, desktop launcher and removal](docs/install.md).

## Match two monitors

1. Keep one screen as your reference. In GNOME Color, check the existing
   defaults. Select the other **Target monitor** by connector, choose **Open
   current profile** and verify **Source**.
2. In **Patterns**, choose white or neutral gray. Use **Open another window**
   to put the same pattern on each screen. F11 toggles full screen.
3. Enable **Live preview** on the target. Adjust **RGB** gains for white,
   gamma for midtones and **Black lift** for shadows. Check gradients for
   banding. **Compare file** overlays another profile's calibration.
4. **Cancel** requests the original gamma ramps and keeps your edits.
   Preview also times out after 20 seconds by default, restarting with each edit.
5. Give the result a distinct description. **Export ICC** writes a validated
   new file. **Apply** installs a copy and tries it as the default. Choose
   **Keep changes** within the countdown to retain it. **Revert** or timeout
   requests the previous default. Installed copies remain.

For offline work, leave **Offline editing** selected and open an ICC v2 or v4
RGB display profile or choose **New sRGB**. **Save preset** stores adjustments
to load over another source. Import or export JSON via **Presets**. Monitor
identifiers are omitted by default. ICC files can still contain private metadata.

## Limits and recovery

- Use separate SDR outputs. HDR, mirrored displays, X11 and other compositors
  lack supported display integration. Other gamma loaders can override preview.
  Advanced hue and saturation affect test patterns only.
- Preview and activation need responsive desktop services. After interruption,
  check GNOME Color and use **Recover changes** on the original monitor.
  Read the [user guide](docs/guide.md) before changing a display.
- Export requires a filesystem with hard links. Existing files are never replaced.

See [compatibility and verification](docs/verification.md), [ICC processing](docs/processing.md),
[changes](CHANGELOG.md) and the [roadmap](ROADMAP.md).

## Project

[Contribute or report a bug](CONTRIBUTING.md) · [Report a vulnerability privately](SECURITY.md) ·
[MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
