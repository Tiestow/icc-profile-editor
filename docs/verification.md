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

## Default activation on colord 1.4.8

The owner verified installation, registration and association on Ubuntu GNOME
Wayland. The editor reported an unconfirmed default and the previous selection
remained. Manual activation with colormgr succeeded.

The [device API](https://www.freedesktop.org/software/colord/gtk-doc/Device.html)
defines wildcard qualifier lookup as a default query. The [1.4.8 daemon](https://github.com/hughsie/colord/blob/1.4.8/src/cd-device.c#L880-L890)
skips internal index zero during promotion. Its public list groups soft EDID
profiles last. The exact relation and internal ordering during the incident
are unknown. The editor requests activation once and rechecks the default.
Only a still-soft mapping with the old default unchanged qualifies for an
in-place hard upgrade followed by verification.

- [ ] Repeat Apply on the intended monitor and compare the wildcard result,
  GNOME Color selection and visible output. Check the other monitor is unchanged.
- [ ] Verify Restore previous, including after login. If activation fails,
  record the relation and whether the wildcard result changed before manual
  activation. Keep machine-specific identifiers private.

## Duplicate description check

The owner confirmed automatic installation, registration and activation after
changing the description. This does not isolate a name collision from a content
or registration ID collision. Verify the amber warning against a second display,
then repeat Apply with identical bytes under a different filename and confirm
the existing registration is reused.

## ICC publication and stale registrations

The owner observed a colord object pointing at a vanished temporary filename
while the final ICC existed. The file's SHA-256 determines its installed name.
The colord identifier uses `icc-` plus MD5 of the complete file. The embedded
ICC profile ID is a separate field. Duplicate descriptions alone do not
explain the observed filename.

The owner confirmed that the latest hardware registration tests passed after
the publication fix. For UI verification, check that the amber warning stays
in place and that hovering shows the profile title and filename in both themes.

- [ ] Apply a new mild edit on the approved GNOME setup. Observe creation
  events in the ICC directory and verify only the complete final file appears.
- [ ] Verify colord lookup by filename and by content ID returns the same
  object with the correct filename. Check association, default and restoration.
- [ ] If an old temporary registration remains, verify the recovery message,
  then repeat after signing back in. Check that unrelated profiles remain intact.

## Release candidate acceptance

Use synthetic files and fake displays in automation. The following checks
require owner approval and remain outstanding on real hardware.

- [ ] On the KTC M27P6 (DP-1) and Gigabyte G27Q20 (HDMI-1), record both defaults. Check Keep, Revert, Escape, close and unattended expiry with a mild edit for Apply, Set default and Restore previous.
- [ ] Verify countdown placement on the other display where possible. Check that rollback needs no keyboard or pointer input.
- [ ] Verify interruption and explicit recovery, concurrent instances, changed defaults, unrelated gamma changes, disconnection, policy refusal and post-login persistence.
- [ ] Observe manual export and automatic installation in the watched directory. Verify complete bytes at first visibility, correct colord filenames and duplicate reuse.
- [ ] Verify catalogue notifications and fallback refresh after service restart.
- [ ] Check keyboard access, Orca and native Wayland scaling at 100%, 125%, 150% and 200%. Offscreen geometry testing alone cannot establish native behavior.

## Dependency and integration gates

CI scans the pinned development set and separately resolved runtime wheels on
push, pull requests and weekly on the default branch. An incomplete scan fails
separately from advisory findings. Python advisories cannot cover all native
Qt components, system LittleCMS or distribution backports. Review native
security updates separately. Review Dependabot changes manually. Require
passing CI and human approval before merging short-lived branches or releasing.
