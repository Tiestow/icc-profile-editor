# Implementation checkpoints

Each phase builds on the preceding checkpoint.

- [x] P0 Curves and diagnostics pass numeric tests including blue at 85%.
- [x] P0 Parse and rebuild ICC v2/v4, verify tag preservation and LittleCMS acceptance on real and synthetic data.
- [x] P1 Versioned presets round-trip and reject invalid settings.
- [x] P1 Qt workbench edits, inspects, plots and exports profiles offscreen.
- [x] P2 Discover both displays read-only and test assignment with fakes.
- [x] P2 Exercise debounced preview, cancellation and rollback with fakes.
- [x] P3 Check generated patterns and independent comparison windows.
- [x] P4 Test preview-only cross-channel effects and isolation from ICC.
- [ ] P5 Verify packaging, launcher, documentation, themes and full suite.
- [ ] Manual hardware acceptance with owner permission, including Wayland preview, rollback and persistence.
