# Screenshot guide

These are captures of the running Qt application at 1440 × 900 logical pixels,
100% scale, using the offscreen platform. They show offline editing with
desktop services unavailable. No monitor data or hardware results are simulated.

## Reproduce the workbench

Use a clean account or temporary home with empty XDG directories and no desktop
bus access for offline captures. A clean home also prevents importing legacy
presets. Use **New sRGB**, leave the target offline and set **Export description**
to “Warm white”. Set global gamma to 1.10, green gain to 96% and blue gain to
85% with channels unlinked. Leave other controls at their defaults.

- [Light workbench](workbench-light.png) and [dark workbench](workbench-dark.png).
  Choose the theme in **Settings**, return to **Basic** and show both side panels.
- For `curves.png`, choose dark mode and **RGB**. Widen the inspector and
  select **Compare** with all three channels visible.

![RGB controls beside a widened graph comparing linear sRGB ramps with lower green and blue gains and adjusted gamma](curves.png)

- For `patterns.png`, choose light mode and **Patterns → Color patches**.
  Leave preview effects unchanged.

![The Patterns tab shows a grid of color and gray patches and a button to open a synchronized comparison window](patterns.png)

## Timed confirmation (owner capture pending)

A real activation requires separate authorization. During an approved GNOME
Wayland session, use a 1440 × 900 workbench at 100% scale. Record the original
known-good default and verify the target. Use a mild edit with a generic
description and the default 20-second timeout. Choose **Apply** and confirm
the intended display only if safe. Wait for **Keep display changes?**.

Press Print Screen, choose **Window**, select just the confirmation dialog
at its natural size and capture while the countdown and both buttons are
visible. Choose **Revert** or let the timer expire. Verify the prior default
and output in GNOME Color. If interrupted, follow the [recovery guide](../guide.md#troubleshooting).

Save as `docs/screenshots/confirmation.png` only after review. Suggested alt
text is “Timed profile confirmation with seconds remaining before automatic
restoration and buttons to keep changes or revert.”

Inspect each PNG at full size and check metadata before committing. Exclude
accounts, paths, notifications, serial numbers, EDID hashes, private profile
or preset names and unrelated desktop content. Retake unsafe captures.
