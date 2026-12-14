# Screenshot guide

The workbench images are captures of the running Qt application at 1440 × 900 logical pixels,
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

## Timed confirmation

After activation, **Keep Changes** accepts the new profile. **Revert**
requests immediate restoration of the previous profile. If the countdown
expires, the application attempts restoration automatically. See the
[recovery guide](../guide.md#troubleshooting) if restoration is interrupted.

![Live confirmation dialog showing 15 seconds until automatic restoration of the previous profile, with Revert and Keep Changes buttons](confirmation.png)
