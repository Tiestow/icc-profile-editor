# ICC Profile Editor

Visually match RGB monitors on Linux with a PySide6 workbench. Open a display
profile or start with sRGB, compare calibration curves, edit channel ramps,
save presets and export a validated ICC copy. File editing works offline.
GNOME Wayland users can select a target for temporary gamma preview or
confirmed profile assignment.

This is visual matching. Measuring a display's characterization requires other
equipment. The editor preserves the source characterization and keeps hue
and saturation effects inside its test patterns.

## Install on Ubuntu

Use Python 3.11 or newer with venv support and the system LittleCMS 2 runtime
(Ubuntu packages `python3-venv` and `liblcms2-2`). Display operations also
require colord, a GNOME session with Mutter and access to both D-Bus buses.
Run the application as the signed-in desktop user.

From the project directory, create an isolated installation.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
icc-profile-editor
```

Optionally run `icc-profile-editor-install-launcher` inside the environment
to install the application menu entry and icon for your account. The launcher
uses that environment's Python. Keep the environment in place. Rerun the
installer after moving it. To remove the launcher, remove only
`applications/icc-profile-editor.desktop` and
`icons/hicolor/scalable/apps/icc-profile-editor.svg` under your XDG data home.

## Match two displays

1. Select the **Target monitor** by connector and choose **Open current profile**.
   Check **Source** against the default shown in the sidebar.
2. Open **Patterns** and put the same white or gray image on both monitors.
3. Enable **Live preview** on the target. Match whites with RGB gain, then
   compare midtones with gamma and near-black steps with Black lift.
4. Cancel to restore the previous ramps while keeping edits. **Export ICC**
   writes a new file. **Apply** installs a copy and requests a new default.
   **Save preset** keeps adjustments for reuse.

The **Basic** tab keeps the workflow available. **Settings** controls click
increments and the 20-second preview timer. Advanced hue and saturation
controls affect the application's patterns only. For upgrades, see
[preset migration and preferences](docs/processing.md#storage-and-migration).

## First offline edit

1. Open a copy or original monitor profile via **File → Open**. Existing files
   are read-only to the editor. Leave the monitor selector on **Offline editing**.
2. On **RGB**, leave channels unlinked and set **Blue gain** to 85%.
3. Compare the curves. A linear source ends at about 0.850 blue.
4. Choose **Export ICC** and a new filename ending in .icc or .icm.
   Reopen the result to inspect it. Use a directory outside the desktop's
   watched ICC folder for offline experiments.

See the [user guide and troubleshooting](docs/guide.md) before enabling
display changes. Preview and assignment depend on the compositor and driver.
The [verification record](docs/verification.md) separates read-only hardware
observations from tests with simulated displays.

## Develop

The pinned environment targets Ubuntu 26.04, Python 3.14 on x86-64.
For other supported Python versions use `python -m pip install -e '.[dev]'`
in a fresh venv to resolve compatible versions.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements-dev.txt
python -m pip install --no-build-isolation --no-deps -e .
python -m icc_editor
python -m pytest -q
ruff check icc_editor tests
ruff format --check icc_editor tests
python -m build --no-isolation
```

The test suite uses offscreen Qt and fake display writers. No user profile
fixtures, physical monitors, elevated privileges or X11 tools are needed.
You can pass one ICC path to either entry point.

- [Architecture and decisions](docs/decisions/0001-desktop.md)
- [ICC processing and preset format](docs/processing.md)
- [Stabilization checklist](tasks/stabilization.md)
- [Installation and recovery decisions](docs/decisions/0002-stabilization.md)

The application is [MIT licensed](LICENSE). Imported engineering guidance has
its [own attribution and license](docs/engineering/LICENSE).
