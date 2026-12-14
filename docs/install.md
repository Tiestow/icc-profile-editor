# Installation and removal

## Requirements

Use a normal Linux desktop account. Python 3.11+ is required. CI covers
3.11–3.14. Choose a version with compatible NumPy and PySide6 Essentials
wheels. On Ubuntu, check for `python3`, matching `python3-venv`, `liblcms2-2`,
`libgl1`, `libegl1` and `libxkbcommon0`. Use Git for the repository method.
A Wayland session also needs the Wayland client libraries. Minimal systems
may need additional [Qt platform libraries](https://doc.qt.io/qt-6/linux-requirements.html).
Use your distribution's package manager for missing system libraries.

For display operations use GNOME Wayland with Mutter, colord, session and
system D-Bus access and independent SDR outputs. Run in the signed-in session.
Without those services you can still edit and export locally.

## From GitHub

The repository follows development on the default branch. For a specific
release use its wheel when available.

```sh
git clone https://github.com/Tiestow/icc-profile-editor.git
cd icc-profile-editor
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
icc-profile-editor
```

## From a release wheel

Find published packages on
[GitHub Releases](https://github.com/Tiestow/icc-profile-editor/releases).
For 0.1.0, download the wheel, `icc_profile_editor-0.1.0.tar.gz` and
`SHA256SUMS` into an empty directory. Use the attached archive instead of
GitHub’s automatic source download. In that directory, verify both files
with `sha256sum -c SHA256SUMS`. Continue only if both pass.
Use the actual downloaded filename for other versions.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install ./icc_profile_editor-0.1.0-py3-none-any.whl
icc-profile-editor
```

Both methods install dependencies into the environment. Keep the directory
in place. To launch again, return there and activate with
`. .venv/bin/activate`, or run `.venv/bin/icc-profile-editor` directly.
An optional ICC path opens a document.

## Application menu

In the activated environment run `icc-profile-editor-install-launcher`.
It installs a per-user icon and desktop entry pointing to this Python.
Reinstall the launcher if you recreate the environment elsewhere.

## Local files

Absolute XDG overrides replace the defaults below. Exports go where you choose.

| Root and default | Relative location | Purpose |
| --- | --- | --- |
| `XDG_DATA_HOME` · `~/.local/share` | `icc-profile-editor/presets.json` | Local adjustments and optional monitor identities |
| Same data home | `icc/icc-editor-<sha256>.icc` | Installed copies in the desktop's shared profile directory |
| `XDG_CONFIG_HOME` · `~/.config` | `icc-profile-editor/settings.json` | Theme, layout, steps and timeout |
| `XDG_STATE_HOME` · `~/.local/state` | `icc-profile-editor/` | Previous defaults, display lock and recovery journals |
| `XDG_CACHE_HOME` · `~/.cache` | No required application cache | Reserved |

See [legacy preset migration](processing.md#storage-and-migration).

## Uninstall

1. Cancel preview, resolve pending changes and check the actual default in
   GNOME Color. If interrupted, follow [recovery instructions](guide.md#troubleshooting)
   first. Close every instance.
2. If you installed the launcher, remove only these two files from the data
   home used at installation. Check the paths first if you changed XDG settings.

   ```sh
   data="${XDG_DATA_HOME:-$HOME/.local/share}"
   case "$data" in /*) ;; *) data="$HOME/.local/share" ;; esac
   rm -i -- "$data/applications/icc-profile-editor.desktop" \
     "$data/icons/hicolor/scalable/apps/icc-profile-editor.svg"
   ```

3. In the installation directory run `.venv/bin/python -m pip uninstall icc-profile-editor`.
   If activated, run `deactivate`. You may remove a dedicated `.venv` after
   checking it contains nothing else you need. Keep your own files and edits.

Removing the program leaves profiles, associations, presets and settings intact.
For optional cleanup, back up wanted presets and remove only the application's
own data and configuration folders. Keep state until recovery is resolved.
Deleting `preview.json` or `activation.json` can lose the information needed to
restore the previous ramps or default. Removing other state loses restore history.

**Never delete an active ICC.** Select and verify a known-good replacement
on every affected display first. Check associations in GNOME Color and retain
any file still referenced or needed for recovery. Never remove the shared
`icc` directory as part of uninstalling the editor.
