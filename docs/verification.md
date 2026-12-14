# Compatibility and verification

## Owner-confirmed hardware acceptance

The owner confirmed successful practical acceptance for 0.1.0 on Ubuntu
GNOME Wayland. The owner reported visually matching a Gigabyte G27Q20T
to a KTC M27P6 using RGB gain, individual gamma and black lift. The display
inventory reported the Gigabyte as G27Q20. Earlier field checks included
export and manual installation. The owner subsequently confirmed automatic
installation, registration and activation and successful registration checks
after the publication fix.

This is practical acceptance of the setup as a whole. No instrument
measurements or individual results for every rollback, failure or driver
combination are implied. Earlier read-only inspection on Ubuntu 26.04 with
Python 3.14 and colord 1.4.8 found independent gamma controllers and readable
defaults. It included opening and rebuilding local profiles in memory.

## Automated evidence

For the original revision now mapped to `4a16d62fc9d1771557876a95e94dd6d7333a803e`, 149 tests and all
five GitHub CI jobs passed. Check [Desktop checks](https://github.com/Tiestow/icc-profile-editor/actions/workflows/ci.yml)
for subsequent revisions.

| Coverage | What it establishes |
| --- | --- |
| Regression suite | Synthetic v2/v4 round trips, native LittleCMS validation, malformed input handling, curve math, presets, file publication and concurrency checks |
| Mocked platform tests | Simulated display selection, registration, preview, timed decisions and recovery. An isolated D-Bus check also passed a synthetic ICC descriptor to a fake receiver. |
| Offscreen Qt | Workbench interaction, pattern windows, theme and layout checks, accessible control names. CI runs UI checks at 100%, 125%, 150% and 200% on Python 3.14. |
| Packaging | CI builds a source distribution and wheel, installs the wheel in a clean environment and checks the launcher and offscreen window on Python 3.11–3.14. |

## Compatibility limits

- Offline editing requires compatible Linux libraries. Ubuntu GNOME Wayland
  is the primary tested display environment. Other hardware, GPU drivers,
  distributions, native scaling and screen-reader combinations require
  separate verification. Offscreen tests cannot establish physical output.
- Use independent SDR outputs. HDR, mirrored outputs, X11 and other
  compositors have no supported display integration. External gamma loaders
  and Night Light can replace or interfere with ramps.
- Missing desktop services or permissions can prevent detection, activation
  or rollback. A crash or disconnection can interrupt recovery. Keep the
  journals and follow [troubleshooting](guide.md#troubleshooting).
- Atomic publication needs exclusive hard links from staging to destination.
  The watched ICC directory must share a filesystem with its resolved parent.
  Use another filesystem for export if necessary.

## Repeat checks for future changes

Only with explicit hardware authorization, record known-good defaults first.
Check target isolation, Cancel, Keep, Revert, timeout, interruption, recovery
and login persistence. Check registration filenames, duplicate reuse and
catalogue refresh. Record results separately for each tested setup without
personal paths or identifiers. Check keyboard navigation, Orca and native
scaling in both themes.

CI audits pinned development packages and separately resolved runtime wheels.
An incomplete scan fails separately from advisory findings. Review system
LittleCMS, native Qt and distribution security updates separately. Require
passing CI and human approval before merging or releasing.

## Before publication

- Have the owner review repository history and provenance separately, confirm
  the required CI checks and human review on `main`, and arrange
  [private reporting](../SECURITY.md#repository-administration).
- [x] Include the live [timed confirmation](screenshots/README.md#timed-confirmation)
  and review its visible content and PNG metadata for private information.
  This capture documents the decision prompt. It does not establish rollback success.
- [ ] Recheck all [screenshots](screenshots/README.md) if replaced.
  Set the changelog date only during an approved release.
- Inspect wheel metadata and archive contents, including `tar -tvf` output.
  A local setuptools source archive can expose the builder's account and
  group in tar headers. Keep raw builds private. If distributing a source
  archive, use a neutral build account or normalize ownership and verify
  the resulting archive before attaching it.

For example, from a clean checkout after building, use GNU tar to repackage
the project's own source archive in a fresh directory. Compare file contents
and verify the wheel builds from that archive.

```sh
stage=$(mktemp -d)
archive=icc_profile_editor-0.1.0.tar.gz
tar -xzf "dist/$archive" -C "$stage"
tar --owner=0 --group=0 --numeric-owner -czf "$stage/$archive" \
  -C "$stage" icc_profile_editor-0.1.0
tar -tvf "$stage/$archive"
python -m pip wheel --no-deps --wheel-dir "$stage" "$stage/$archive"
```
