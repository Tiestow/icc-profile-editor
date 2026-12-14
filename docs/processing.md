# Profile processing

## ICC structure and validation

The reader accepts RGB display profiles with XYZ or Lab PCS, ICC major version
2 or 4, up to 64 MiB and 4,096 tags. It checks the signature, declared length,
table bounds, alignment, duplicates, partial overlaps and calibration encoding.
Shared data blocks are allowed. Unknown tags remain opaque. LittleCMS opens the
profile, reads available description, white point, RGB TRC, primary and VCGT tags
and constructs an RGB-to-sRGB transform. This tests usability of the selected
transform. It cannot certify every private tag, rendering intent or profile's
physical accuracy.

The writer packs a fresh directory, preserves shared blocks, pads to 4 bytes,
sets the final size and reopens the bytes through the same independent LittleCMS
checks before export. It replaces the profile description (v2 ASCII desc or v4
English mluc) and calibration. Characterization, including matrix, TRCs, A2B and
B2A LUTs, remains byte-identical. v2 reserved ID bytes are cleared. v4 uses MD5
over the complete profile with flags, rendering intent and ID zeroed temporarily,
as specified by [ICC.1:2022 section 7.2.18](https://www.color.org/specifications/ICC.1-2022-05.pdf#page=37).
A profile ID serves as a format fingerprint.

Only the GNOME installation copy can additionally omit conflicting
MAPPING_device_id and EDID_md5 dictionary records, and only for the same
EDID model. Other mismatches are rejected. Unreferenced dictionary payload bytes
can remain. Exports can contain original filenames, serials and identifying metadata.

## VCGT

The source calibration is separate from the profile's characterization TRCs.
An absent VCGT starts as 256 linear samples per channel. Three-channel tables
use their original sample count and normalize unsigned 8- or 16-bit integers by
255 or 65535. Formula tags are sampled at 1,024 points using
`minimum + (maximum − minimum) × input^gamma` with signed 16.16 parameters.
Unsupported or malformed calibration blocks stop import. At neutral settings
an existing raw VCGT is retained. The linear bypass uses a uniform ramp of the
same working length. Generated tables store nearest 16-bit samples, channel
by channel, big endian. Preview resamples linearly to the compositor ramp size.

For each float64 baseline output x in [0,1] and channel c, the editor calculates

```text
p = 1 / (global_gamma × channel_gamma)
a = 0.5 + (x^p − 0.5) × contrast/100 + lift/100
output = clamp(a × gain_c/100 × brightness/100 × tint_c, 0, 1)
```

Increasing gamma lightens midtones. Gain and digital brightness attenuate
the entire signal. Contrast pivots around half scale. Lift adds a fraction
of full scale before attenuation. Each edit starts from the original baseline.
Clipping warnings flag multiple samples at either endpoint. Decreases are
reported separately. Level estimates count distinct rounded 8-bit values at
256 equally spaced inputs. These estimates do not measure display bit depth.

Temperature is a relative visual aid. Zero means unchanged. The following
slider anchors are linearly interpolated in Kelvin. They are
design choices without a measured white-point guarantee.

| K | Red | Green | Blue |
| --- | --- | --- | --- |
| 3000 | 1 | .70 | .43 |
| 4500 | 1 | .85 | .73 |
| 6500 | 1 | 1 | 1 |
| 8000 | .87 | .91 | 1 |
| 10000 | .79 | .86 | 1 |

## Cross-channel operations

A per-channel ramp cannot make red depend on green. A matrix can mix channels
linearly, and a multidimensional LUT can encode nonlinear interactions. Changing
a monitor characterization affects color-managed conversions and cannot guarantee
the requested effect for every surface. The inspected Mutter DisplayConfig
interface exposes gamma arrays and a separate output matrix. It provides no
general six-axis LUT control. This editor leaves output matrices alone.
See [Mutter 50.1 display handlers](https://github.com/GNOME/mutter/blob/50.1/src/backends/meta-monitor-manager.c#L2997)
and [profile assignment](https://github.com/GNOME/mutter/blob/50.1/src/backends/meta-color-device.c).

For preview, convert the pattern's normalized RGB code values to HSV. Interpolate
the hue shifts and saturation factors of adjacent sectors every 60 degrees around
the original hue circle, starting at red, then yellow, green, cyan, blue and magenta.
Add global and interpolated rotation modulo 360 degrees. Multiply saturation
by the global and interpolated factors and clamp to [0,1]. Keep value fixed
and round back to 8-bit RGB. This has no path to the ICC writer or hardware.

## Preset schema v1

A portable example for the blue experiment follows.

```json
{
  "version": 1,
  "name": "Warm white",
  "monitor": "",
  "linear": false,
  "values": {"blue_gain": 85}
}
```

All five top-level fields are required. The name is printable, nonblank and
at most 80 characters. The monitor is an opaque string of up to 512 characters,
empty for portable settings. Linear is a boolean. Unknown controls are rejected.
Omitted controls use defaults. Export includes all controls.

| Values key | Range | Default |
| --- | --- | --- |
| red_gain, green_gain, blue_gain, brightness | 0–100 | 100 |
| red_gamma, green_gamma, blue_gamma, gamma | 0.5–2 | 1 |
| contrast | 50–150 | 100 |
| lift | −10–10 | 0 |
| temperature | 0 or 3000–10000 | 0 |

The library is a JSON array at `$XDG_DATA_HOME/icc-profile-editor/presets.json`.
The library and individual imported files have a 4 MiB limit. Installed copies
are named `$XDG_DATA_HOME/icc/icc-editor-<sha256>.icc`. State under
`$XDG_STATE_HOME/icc-profile-editor/` includes the recovery journal
`preview.json`, an advisory lock, and previous profile paths keyed by a hash
of display identity. Data and state default to ~/.local/share and ~/.local/state.

## Storage and migration

Only absolute XDG overrides are used. Missing, empty or relative values select
the defaults below. No cache directory is required during ordinary editing.

| Variable | Default | Contents |
| --- | --- | --- |
| XDG_DATA_HOME | `~/.local/share` | Presets, icc, applications and icons |
| XDG_CONFIG_HOME | `~/.config` | `icc-profile-editor/settings.json` |
| XDG_STATE_HOME | `~/.local/state` | Previous defaults, preview and activation recovery |
| XDG_CACHE_HOME | `~/.cache` | Reserved |

When the destination library is absent, the editor validates and copies
`~/.local/data/icc-profile-editor/presets.json` without replacing any destination.
The original stays in place. Invalid libraries and symbolic links are skipped.
If both libraries exist, the new one takes precedence. To retrieve a missing
preset, export it as a single JSON record from the older library and import
that record via Presets. Existing ICC files are never migrated. Run the
launcher installer again to populate the corrected applications and icons folders.

Settings version 1 stores the theme, percentage, gamma and temperature click
steps, timeout in seconds, Qt geometry as hexadecimal, three splitter sizes
and sidebar and inspector visibility. Invalid values fall back to defaults.
Window placement depends on compositor policy. Preferences are saved on normal
close. Neither display selection nor preview is resumed at startup.

## Release hardening

Display integration targets Ubuntu GNOME Wayland. Other compatible Linux
desktops can edit offline. HDR, X11, KDE and other compositors have no
supported display integration.

The inspector uses best-effort metadata decoding. Installation requires a
bounded dictionary with complete, unique keys, well-formed UTF-16 and
consistent display bindings. The same-model exception described above only
applies after strict parsing. Conflicting evidence stops installation.

Manual export and installation flush and verify a staging file before an
exclusive link. The resolved XDG ICC tree uses its parent for staging.
Other export folders can stage locally. Failure never triggers direct writing
into a watched directory. Exported ICCs can include serial numbers, device
identifiers, original filenames and other metadata.

Preset mutations take a separate advisory lock and reload the library.
Stale changes to the same record fail. Version 1 JSON exports default to an
empty monitor field. Explicit association export preserves the local key.

The display writer holds the same advisory lock through the trial and decision.
Before publication or activation, activation.json records the display identity,
previous default path and SHA-256 fingerprints of previous and requested ICCs.
The registered object path is added once known. A worker deadline starts after
default and content verification. Keep rechecks both. Recovery rechecks identity,
the original association and contents, and the expected trial state before a
write. The record remains until Keep or verified restoration. Recovery restores
the default rather than removing new associations. The compositor controls
actual rendering. A verified colord selection cannot prove visual output.

Live preview checks both input curves and quantized resampled ramps. Visual
diagnostics are heuristics. Invalid numerical data remains an error. Persistent
profile activation delegates ramp generation to GNOME. The editor does not
assume access to those effective ramps.

Catalogue signals invalidate a read-only background snapshot. A two-minute
fallback and a shorter failure retry preserve the last successful list. Device
scans have a three-second aggregate D-Bus budget. Optional catalogue refresh
has a six-second budget with cancellation between requests and files. Kernel
file reads and in-flight calls can still take time.
