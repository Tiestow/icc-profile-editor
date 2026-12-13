# User guide

## Choose a baseline

Open an ICC or ICM file, or create a generic **New sRGB** document. To work
from GNOME, select the monitor by model and connector, select one of its
associated profiles and click **Open**. The first entry is the current default.
Selecting a monitor alone changes the target and preset association. It leaves
the open document in place. Check the window title before previewing or applying.
See **Settings** for vendor, connector, device ID, EDID hash and associated
filenames. The sidebar can be collapsed with Ctrl+B.

The editor has one working document. Export or save a preset before opening
another document or quitting. **Compare file** (Ctrl+Shift+O) overlays another
file's calibration as the reference without changing the document. **Use source**
returns to the imported baseline. **Profile information** describes the source,
including its XYZ and tone-response data where available.

## Match displays

1. Choose consistent room lighting. Use the same picture mode during comparison.
   Disable Night Light or changing display effects during the exercise. Start in SDR.
2. In **Patterns**, choose white or gray. Open another window for each display.
   Move the windows with the desktop's normal window controls. F11 toggles full
   screen. Escape returns to windowed mode or closes a window. All views share
   one pattern. Use gradients, near-black and near-white steps, then color patches.
   These are illustrative RGB patches without reference measurements.
3. Keep the better-matched display as a reference. Open the other monitor's
   current profile. Use **Basic** for digital brightness, contrast, lift, global
   gamma and approximate warmth. A lower digital brightness reduces output
   code values and can cost tonal detail. It leaves backlight power unchanged.
4. Use **RGB** to adjust one channel at a time. Reducing blue usually warms white.
   Linking sets all three gains or all three gammas to the next edited value.
   Type a value and press Enter, or use arrow keys for fine steps.
5. Check the chart with the pointer or Left and Right keys. Toggle channels
   separately to distinguish coincident lines. Compare the short baseline marks
   with the longer edited marks. Watch for decreasing segments, black or white
   clipping and the estimated count of distinct 8-bit output levels.
6. **Reset** affects a control, including any linked channels. **Reset all**
   (Ctrl+R) returns to imported calibration. The linear checkbox explicitly
   bypasses that calibration while retaining the adjustments. Ctrl+Z and
   Ctrl+Shift+Z undo and redo adjustment states, including preset loads.
7. **Advanced** uses a patch preview and also affects the Patterns windows.
   Choose Global or one of six hue sectors. Reset these effects before
   comparing unmodified patterns. They are excluded from ICCs and presets.

## Preview and apply

**Live preview** temporarily writes the edited ramps to the selected display.
It starts off. A 350 ms pause after editing starts an update. Each edit restarts
the 20-second timeout. **Cancel**, toggling off, opening another source,
normal close or timeout requests the original hardware ramps. Cancel keeps
your edits. The preview replaces the entire active ramp and may temporarily
supersede Night Light or other corrections. No temporary ICC files are registered.

**Apply** asks before installing an edited copy in the per-user ICC directory
and making it the target's default. Check the model, connector and description.
Any active preview is rolled back first. Near-black edits with all ramp maxima
below 10% are restricted to offline export. Use **Set default** to activate an
existing associated profile directly. **Restore previous** selects the preceding
default recorded by this editor if still associated. These are persistent actions.
The editor never deletes installed profiles. Keep a known-good profile available
in GNOME Settings → Color.

## Presets

**Save** stores the adjustments, linear bypass and selected monitor association.
Choose offline editing to save a general preset. Double-click or select and
**Load**. Loading across monitors asks for confirmation. This applies the
settings to the open source, so a different baseline can produce a different
result. Use **Presets** to rename, duplicate, delete, import or export JSON.
Files contain monitor identifiers when associated. Review before sharing.
See [format and locations](processing.md).

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Display service unavailable | Start inside your GNOME desktop session. Check colord is running and accessible. Hover over the message for details. Offline editing still works. |
| Display unavailable or mirrored | Use separate active outputs. Check device enablement in Color settings. The editor requires matching connector, model and serial and checks again before writing. |
| Preview refused or overwritten | Leave HDR, Night Light and third-party gamma loaders off for testing. The desktop must support reading and setting ramps. Use exported copies and GNOME Color if it does not. |
| Preview interrupted | Reconnect the original display on its original connector, select the original default and use **Recover preview**. Recovery checks the saved device, profile and current ramp. It never runs automatically at startup. |
| Recovery stopped after external changes | Re-select a known-good default in GNOME. If necessary sign out and back in. Only after verifying normal output and closing all editor instances, move the stale preview.json out of the state folder. |
| Registration timed out | Check GNOME Color for the installed copy. Sign in again if directory monitoring missed it. Retrying identical bytes reuses the same path. A partial failure can leave a permanent copy or association. |
| File already exists | Choose a fresh name. The editor refuses to replace even an earlier export. ICC v2 descriptions use printable ASCII. |
| Different display binding | Open the source for the selected monitor. Copies for another unit of the same EDID model have stale mapping records removed during installation. |
| Missing LittleCMS or Qt platform plugin | Check the system runtime, desktop libraries and selected virtual environment. For native Wayland diagnostics try `QT_QPA_PLATFORM=wayland python -m icc_editor`. |
