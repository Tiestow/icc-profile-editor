# Changelog

This project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and [Semantic Versioning](https://semver.org/).

## 0.1.0 - 2026-12-14

[Initial public release notes](docs/release-0.1.0.md)

### Added

- Offline ICC v2 and v4 RGB display-profile editing with preserved characterization.
- RGB gains, channel and global gamma, brightness, contrast, black lift and
  temperature adjustments with undo and redo.
- Calibration curve overlays, channel inspection, clipping diagnostics and
  synchronized monitor test patterns.
- Preset management and JSON exchange with monitor identity omitted by default.
- GNOME Wayland monitor selection, live gamma preview and timed confirmation
  for persistent profile changes.
- Guarded recovery after interruption and locks for concurrent display and preset changes.
- Validated ICC publication without overwriting existing files, plus warnings
  for duplicate descriptions in the desktop catalogue.
- System, light and dark themes, keyboard controls and accessible control names.
