# Linux ICC Profile Editor v1

The supplied project specification and its P0–P5 sequence govern this branch.
The request for autonomous end-to-end implementation replaces intermediate
specification and planning approval pauses. Merge and release still require review.

Build an offline RGB display profile editor for visual monitor matching.
Keep parsing, serialization, color math and LittleCMS independent of Qt.
Use typed D-Bus calls for GNOME. Reject ambiguous monitor targets and unsupported
profiles. Never overwrite source files. Keep cross-channel effects in test images.
Use pytest with synthetic profiles, fake monitor backends and offscreen Qt,
then check real files read-only, build a wheel and exercise the entry point.
No automated test may change a connected display.

See [ordered implementation checkpoints](todo.md). Run python -m pytest and
ruff check icc_editor tests after each slice. Keep Python formatted with Ruff.
