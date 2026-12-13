# Verification record

## Checked on Ubuntu 26.04, Python 3.14

- The wheel installed in an isolated environment. The desktop entry validated.
  A short native Wayland launch opened the Gigabyte original and showed the
  KTC M27P6 on DP-1 and the Gigabyte G27Q20 on HDMI-1. The target stayed offline.
- Read-only queries found colord 1.4.8, both current defaults, associated files
  and independent 1,024-entry RGB gamma controllers. No experimental display
  writes were performed.
- Local read-only checks covered the two target EDID files, Gigabyte original,
  Gigabyte neutral and blue test files, the KTC DisplayNinja v2 matrix/LUT file
  and an additional EDID profile. Neutral and edited copies reopened in memory.
  Unrelated tags compared equal. The Gigabyte original with 85% blue ended at
  55,705 of 65,535, matching the local blue experiment endpoint.
- Pytest exercises synthetic v2/v4 files, native LittleCMS parsing, invalid inputs,
  math, presets, offscreen interactions, patterns and mocked system writes.
  Theme and sizing checks include 1280 × 720, 1366 × 768, 1920 × 1080 and
  narrower windows. Qt accessibility checks cover the slider and spin-box names.
  No extended memory workloads are part of these checks.

## Manual acceptance still required

Only perform display writes on an explicitly approved setup. Record the current
default of each display in GNOME Color first and keep a known-good reference.

- [ ] Check keyboard navigation, scaling and screen-reader output in light and
  dark GNOME sessions. Move two synchronized pattern windows to different
  displays and exercise F11 and Escape.
- [ ] On each target GPU and SDR output, open the correct source. Preview a
  mild change. Check only that display changes. Verify Cancel and automatic
  timeout restore the prior appearance. Compare a linear Gigabyte source at
  100% and 85% blue. Keep the KTC calibration intact.
- [ ] Check recovery after interruption and loss of the selected output.
  Verify an unrelated monitor never receives the restore operation.
- [ ] Confirm Apply, inspect the new default, sign out and back in to check
  persistence, then restore the preceding default. Check file permissions
  and failure handling under the target session's policy.
- [ ] Check driver-specific gamma behavior on NVIDIA and AMD. HDR, Night Light,
  mirrored outputs and other compositor pipelines have no support guarantee.

Do not infer physical calibration accuracy from these checks.

## Owner field result and stabilization checks

The owner visually matched a Gigabyte G27Q20T to a KTC M27P6 on Ubuntu
GNOME Wayland using RGB gain, individual gamma and black lift. Export and
manual installation succeeded. Apply previously used the wrong data directory.
This observation predates the stabilization changes.

Automated tests use synthetic profiles, simulated displays and offscreen Qt.
An isolated D-Bus transport check delivered a synthetic ICC to a fake receiver
through a Unix file descriptor. This leaves real desktop registration unverified.

- [ ] With XDG_DATA_HOME unset, verify the installed bytes in `~/.local/share/icc`,
  the colord filename and association, and the intended default on both displays.
  Repeat with an absolute data home shared by GNOME and the editor.
- [ ] Check delayed registration, policy denial, manual import and retry. Confirm
  one installed file for identical bytes and verify Restore previous after login.
- [ ] Switch targets with unsaved edits and check cancellation, mismatched-source
  warnings, reconnect and the active default after an external profile change.
- [ ] Test Ctrl and Shift clicks, linked-channel undo, fractional scaling and
  preference restoration. Check repeated edits, closing during preview, timeout,
  interrupted recovery and another instance on the approved setup.
