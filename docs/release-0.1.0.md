# ICC Profile Editor v0.1.0

December 14, 2026 · Initial public release

Match two monitors by eye using synchronized test patterns and a reference
display. This is visual matching. It cannot measure color accuracy or replace
instrument-based calibration.

## Editing and comparison

- Edit ICC v2 and v4 RGB display profiles offline or start from sRGB.
- Adjust RGB gains, global and per-channel gamma, brightness, contrast,
  black lift and temperature. Compare original and edited curves and
  inspect clipping.
- Save, reuse and exchange presets as JSON. Exports omit monitor identifiers
  by default. ICC files can still contain identifying metadata.
- Choose a light or dark theme or follow the system setting.
- Export a validated ICC file while preserving the original characterization.
  The editor refuses to overwrite existing files.

## Display changes

On GNOME Wayland, select a monitor, preview live gamma adjustments and
try a new default profile. Choose **Keep Changes** before the countdown
ends. **Revert** or timeout attempts to restore the previous default.
Disconnection or a service failure can interrupt recovery.
See the [recovery guide](https://github.com/Tiestow/icc-profile-editor/blob/main/docs/guide.md#troubleshooting).

Display integration was tested on Ubuntu GNOME Wayland with independent
SDR outputs. It requires Mutter, colord and D-Bus access. HDR, mirrored
outputs, X11 and other compositors are unsupported for display changes.
Night Light and other gamma loaders can interfere with preview.

## Install on Linux

Use Python 3.11 or newer with compatible NumPy and PySide6 Essentials wheels,
Qt runtime libraries and LittleCMS 2. CI covers Python 3.11–3.14.
Check the [installation guide](https://github.com/Tiestow/icc-profile-editor/blob/main/docs/install.md)
for system packages and desktop launcher setup.

Download the wheel, the attached `icc_profile_editor-0.1.0.tar.gz` and
`SHA256SUMS` into an empty directory. From that directory, run the following
commands. Continue only if both checksums pass.

```sh
sha256sum -c SHA256SUMS
python3 -m venv .venv
. .venv/bin/activate
python -m pip install ./icc_profile_editor-0.1.0-py3-none-any.whl
icc-profile-editor
```
