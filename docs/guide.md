# User guide

## Choose a baseline

Open an ICC or ICM file, or create a generic **New sRGB** document. To work
from GNOME, select the **Target monitor** by model and connector and choose
**Open current profile**. The sidebar shows the default returned by colord separately from the list of associations.
Use **Open** for a different entry. Check **Source** above the export description.
**Load on monitor switch** opts into opening defaults on selection. Otherwise
changing targets keeps the document. Cancelling a load also keeps the document.
After disconnection or ambiguous detection, select the target again. Automatic
refresh never loads a new source. Ctrl+B toggles the sidebar.

A warning appears for conflicting embedded bindings, a different source
monitor or a file associated only with another detected display. Generic and
unbound profiles can still be intentional. Check both monitors before proceeding.
A confirmation cannot override an incompatible embedded installation binding.

The title marks unsaved edits. Before replacing a document or closing, export
an ICC, save a preset, discard or cancel. A preset omits the source and export
description. Export to keep the description. Apply is separate from saving.
**Compare file** (Ctrl+Shift+O) overlays another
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

## Controls and settings

Click above or below the narrow groove within the slider row to move one
step toward that side. The handle can be grabbed within a larger target.
Change steps in **Settings**. Ctrl-click uses the fine step. Shift-click
uses five normal steps. Dragging, arrow keys and typed values retain their
own precision. Each drag is one undo operation, including linked channels.

| Control | Normal click | Fine click |
| --- | --- | --- |
| Percentages | 1 percentage point | 0.1 point |
| Gamma | 0.05 | 0.01 |
| Temperature | 250 K | 50 K |

Temperature steps round to the nearest 50 K. Reset selects Unchanged.
Pattern saturation uses whole percentage points and hue steps by one degree.
Higher temperature looks cooler. Higher gain strengthens that channel.
Higher gamma brightens midtones. Raising contrast separates tones around
middle gray and can clip the ends. Raising lift reveals shadows without
increasing physical contrast. To reduce these effects, lower the value.
The chart's dotted diagonal is linear. Short marks show the original or
external reference and long marks show the edit. The R, G and B readings
help separate overlapping traces. The level estimate describes quantized
output steps and cannot determine the panel's physical bit depth.

## Preview and apply

**Live preview** temporarily writes the edited ramps to the selected display.
It starts off. A 350 ms pause after editing starts an update. Each edit restarts
the timeout (20 seconds by default, configurable from 10 to 60 seconds).
The status bar shows time remaining even with the sidebar hidden. **Cancel**, toggling off, opening another source,
normal close or timeout requests the original hardware ramps. Cancel keeps
your edits. The preview replaces the entire active ramp and may temporarily
supersede Night Light or other corrections. No temporary ICC files are registered.

**Apply** asks before installing an edited copy in the per-user ICC directory
and making it the target's default. Check the model, connector and description.
Any active preview rolls back first. The editor warns about very dark output,
flat regions, bright spikes, lost midtones or tonal range, large jumps and
reversals. Choose **Continue** only if you intend to try that result.
Technical validation still applies. Offline experimentation remains available.

**Apply**, **Set default** and **Restore previous** require a readable existing
default. Select one in GNOME Color first if necessary. After activation is
verified, choose **Keep changes** within the configured timeout (normally
20 seconds). **Revert**, Escape, closing the dialog or waiting requests
restoration of the previous default. The editor prefers another screen for
the dialog when the compositor permits. If you cannot see it, wait without
pressing keys. Reverting leaves installed files and associations in place.

After interruption, reconnect the original monitor and select it. Use
**Recover changes**. If the current default or gamma changed externally,
check GNOME Color before proceeding. Keep a known-good profile available.
Process termination, power loss and desktop service failure can prevent
automatic restoration.

ICC export preserves characterization and source metadata, which may include
device identifiers, serials and original filenames. Review before sharing.
Use a location outside GNOME's watched ICC folder for offline experiments.
Export requires exclusive hard-link publication. Choose another filesystem
if the destination cannot support it.

## Presets

**Save preset** stores the adjustments, linear bypass and selected monitor association.
Choose offline editing to save a general preset. Double-click or select and
**Load**. Loading across monitors asks for confirmation. This applies the
settings to the open source, so a different baseline can produce a different
result. Use **Presets** to rename, duplicate, delete, import or export JSON.
JSON export clears the monitor field unless you explicitly select **Include monitor association**. This option includes the device ID, connector, serial and EDID hash. Local associations stay intact. Review user-entered names before sharing.
See [format and locations](processing.md).

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Display service unavailable | Start inside your GNOME desktop session. Check colord is running and accessible. Hover over the message for details. Offline editing still works. |
| Display unavailable or mirrored | Use separate active outputs. Check device enablement in Color settings. The editor requires matching connector, model and serial and checks again before writing. |
| Preview refused or overwritten | Leave HDR, Night Light and third-party gamma loaders off for testing. The desktop must support reading and setting ramps. Use exported copies and GNOME Color if it does not. |
| Preview interrupted | Reconnect the original display on its original connector, select the original default and use **Recover changes**. Recovery checks the saved device, profile and current ramp. It never runs automatically at startup. |
| Recovery stopped after external changes | Re-select a known-good default in GNOME. If necessary sign out and back in. Only after verifying normal output and closing all editor instances, move the stale preview.json or activation.json out of the state folder. |
| Installation failed | Check write access and disk space. Use Export ICC with a fresh name, then import that file in GNOME Settings → Color for the intended display. |
| Registration failed | Copy the installed filename from the error. In GNOME Settings → Color, select the correct display, add or import that file and enable it. Check again after signing in. Retrying identical bytes reuses the same path. |
| Association or activation failed | A copy or association may already exist. Check the target and default in GNOME Color before retrying or restoring the previous profile. |
| Another instance is previewing | Cancel in that instance first. For a crash, check Recover changes. A timer requires a running application and responsive desktop services. |
| File already exists | Choose a fresh name. The editor refuses to replace even an earlier export. ICC v2 descriptions use printable ASCII. |
| Different display binding | Open the source for the selected monitor. Copies for another unit of the same EDID model have stale mapping records removed during installation. |
| Missing LittleCMS or Qt platform plugin | Check the system runtime, desktop libraries and selected virtual environment. For native Wayland diagnostics try `QT_QPA_PLATFORM=wayland python -m icc_editor`. |

## Duplicate export descriptions

An amber border and a short message under **Export description** flag a
duplicate. Hover over the field or message to see the registered profile
title and filename when available.
Matching ignores capitalization, leading and trailing spaces and repeated
whitespace. The editor checks registered titles and readable ICC descriptions
across displays, including unassigned profiles. It refreshes the list in the
background on catalogue changes and periodically. Without colord, offline editing and export
remain available and the editor cannot check registered names.

Choose a distinct name to make profiles easier to identify. A matching name
alone does not block Apply or Export ICC. Apply can reuse an existing
registration under another filename when the installed bytes match exactly.
Keep that file in place. If colord reports a conflicting ID and the editor
cannot verify identical contents, check GNOME Color and try a different
description. Changing the description also changes the generated ICC bytes.

### Missing temporary profile in colord

Older versions briefly exposed a temporary file inside the watched ICC
directory. GNOME could register its contents under a name such as `tmp87gucvp2`
before the final filename appeared. The installed file can still be valid.

If Apply reports this condition, save your work, sign out of GNOME, sign
back in and check Settings → Color for the intended display. Retry Apply if
needed. If the registration persists, export with a different description to
a new file outside the watched directory and import that copy in Color.
The editor leaves existing registrations and files intact.

Apply stages the complete, synchronized ICC outside the monitored folder
and publishes only the final name. The folder and its resolved parent must
share a filesystem that supports hard links. If staging is unavailable, use
Export ICC and manual import.
