# v0.1.0 stabilization

The owner's stabilization brief defines the scope and order. Its autonomous
execution instruction replaces the separate specification and planning approval
pauses. Keep the existing desktop architecture and processing math. Use
synthetic profiles, isolated directories and fake display writers only.

- [x] P0 Resolve XDG homes and copy valid legacy presets exclusively. Verify install, registration, association and activation including retries.
- [x] P1 Separate target and source, guard writes and verify preview recovery across errors, cancellation and shutdown.
- [x] P2 Exercise track, handle, keyboard and settings interactions. Check guidance in both themes.
- [x] P3 Verify document protection, history grouping, preferences and curve inspection.
- [x] P4 Run offscreen pytest, Ruff, distribution build, clean install, entry point and final review. Document residual hardware gates and configure CI.
- [ ] Owner hardware checks per docs/verification.md before release.

## Review record

Reviewed the clean dc18d27 tree against the stabilization brief, AGENTS.md,
DESIGN.md and the engineering Definition of Done. Review regressions cover
delayed registration on retry, recovery of unsafe data and a competing
migration writer. The display math and serializer remain unchanged.

Python 3.14.4 passed 101 tests, both Ruff checks, sdist and wheel builds,
clean wheel installation, pip check, launcher validation, and an offscreen
entry-point smoke test. The installed wheel reproduced 55,705 at 85% blue.
Light and dark screenshots were reviewed offscreen. The hardware checklist
remains open. Hosted CI results belong to the pushed commit.

## Owner-approved release sequence

- v0.1.0 uses the private stabilization branch for hardening. Separate tasks cover historical identity and provenance remediation, public documentation, screenshots, hardware acceptance and publication. Initial distribution uses repository installs and GitHub Releases wheels with source archives where appropriate. PyPI, AppImage and Flatpak remain deferred.
- v0.1.1 prioritizes smaller UI orchestration components, explicit display states, scheduling and recovery boundaries, simpler Window, Panel and Manager code and stronger transition tests.
- v0.1.2 tentatively targets reproducible builds, pinned release tooling, artifact verification, checksums and release infrastructure. Content-equivalent builds are acceptable for v0.1.0.
