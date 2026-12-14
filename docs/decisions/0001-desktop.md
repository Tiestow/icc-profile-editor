# 0001 · Separate ICC editing from display state

**Status** Implemented for the requested Linux desktop scope.

## Context

Visual matching requires predictable editing of calibrated and EDID-based
profiles. Color-managed rendering and monitor gamma are distinct operations.
Offline export must remain available when GNOME services are absent.

## Decision

Use Python 3 and PySide6 Essentials with native Qt widgets, a normal window
title bar and desktop menus. Use setuptools for isolated wheels. The package
contains its launcher template and SVG assets. The development constraints
record the tested dependency versions.

| Modules | Responsibility |
| --- | --- |
| profile, inspection | Bounded ICC directory parsing, calibration decoding and plain-text inspection |
| writer, lcms | Tag-preserving serialization, sRGB creation and transform validation using the system library |
| curves | Vectorized NumPy math and diagnostics, independent of Qt and D-Bus |
| presets | Validated JSON settings, private atomic writes and XDG paths |
| bus | Typed dbus-next requests to the system colord and session Mutter services |
| system | Stable target selection, permanent copies, assignment and previous defaults |
| preview | Exclusive gamma transaction, fingerprint checks and recovery |
| app, widgets, panel, theme | Document history, controls, chart, serial worker dispatch and theme tokens |
| patterns, effects, comparison | RGB test rasters, HSV preview and synchronized Qt windows |

Raw ICC block preservation avoids rewriting proprietary tags through a color
engine. LittleCMS handles transforms and validation. Rebuilding an sRGB matrix
for an existing monitor would lose characterization. See [processing](../processing.md).

Use Mutter GetCurrentState and colord display metadata to identify active
non-mirrored outputs. The historical XRANDR_name metadata field supplies the
connector without calling XRandR. The UI polls every four seconds and serializes
platform work off the GUI thread. Individual D-Bus requests time out after
three seconds. Display writes require an explicit target and fresh identity check.

Preview reads the actual gamma arrays through GetResources and GetCrtcGamma.
The editor records original samples and expected ramp fingerprints before
SetCrtcGamma, verifies readback and restores on cancel or expiry. It rejects
shared controllers and checks the configuration serial through Mutter. A local
file lock excludes concurrent previews. No temporary profile registration or
profile deletion protocol is needed. A user-confirmed Apply publishes a complete
file via a hard link in GNOME's monitored ICC directory, looks up the resulting
colord profile, adds a hard association if needed and checks the new default.
See [Mutter's profile store](https://github.com/GNOME/mutter/blob/50.1/src/backends/meta-color-store.c).

## Consequences

The default path requires no administrator privileges. Backend availability,
permissions, output topology and timing determine preview support. The GUI
timer and worker must run for automatic rollback. A crash, service failure,
topology change or competing writer can interrupt restoration. Recovery is
explicit and guarded. D-Bus calls across services cannot form an atomic
transaction. Registration or association may succeed before a later step fails.
The editor conservatively keeps installed copies. Use the previous profile or
GNOME Color for recovery. Startup only queries display state.
