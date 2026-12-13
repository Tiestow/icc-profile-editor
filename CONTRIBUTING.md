# Contributing to ICC Profile Editor

Use a bug report or feature request to describe the problem and scope.
Follow the [security policy](SECURITY.md) for vulnerabilities. Write all
project artifacts in English, including UI text, logs, tests and review notes.

## Set up

Start with the [Linux prerequisites](docs/install.md#requirements). From the
checkout, use the pinned Ubuntu 26.04 x86-64 environment with Python 3.14.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements-dev.txt
python -m pip install --no-build-isolation --no-deps -e .
python -m icc_editor
```

On other supported Python versions use `python -m pip install -e '.[dev]'`
in a fresh environment instead of the two pinned installation commands.
Install `setuptools>=77` in that environment for non-isolated builds.

## Boundaries

Read [AGENTS.md](AGENTS.md), the [engineering guide](docs/engineering/README.md)
and [Definition of Done](docs/engineering/references/definition-of-done.md).
Follow [DESIGN.md](DESIGN.md) for all UI changes. Check both themes, keyboard
access, accessible names and scaling. Obtain approval for design changes
that alter the established direction.

Keep [ICC parsing, writing and curve math](docs/processing.md) independent
of Qt. The workbench coordinates documents and controls. The panel schedules
display work through the manager, preview and activation modules. D-Bus
connects to Mutter and colord. See the [desktop](docs/decisions/0001-desktop.md)
and [recovery](docs/decisions/0002-stabilization.md) decisions.

- Preserve existing files, validate untrusted profiles and retain rollback
  and identity checks. Physical display writes require explicit authorization
  for the setup and operation. Routine tests use synthetic profiles, mocked
  display APIs and offscreen Qt.
- Obtain approval before adding or changing dependencies. Explain the need,
  license, platform impact and advisory review. Isolate dependency updates
  and review resolved versions and upstream changes.
- For hardware reports include the session, compositor, GPU, driver, monitor
  model and sanitized steps. Omit private profiles and identifiers. Never
  repeat an unsafe operation just to file a report.

## Verify and submit

```sh
QT_QPA_PLATFORM=offscreen python -m pytest -q
ruff check icc_editor tests
ruff format --check icc_editor tests
python -m pip check
python -m build --no-isolation
```

Use a short-lived branch from current `main`. Make focused commits with
an imperative summary such as `fix: preserve the selected profile on cancel`.
Add regression coverage for fixes. Update user documentation, changelog and
architecture decisions where applicable. Verify installation and the normal
entry point for application changes. Keep extended memory benchmarks out of
routine checks.

Open a pull request to `main` describing the change, risks, checks and
untested scenarios. Review the [verification record](docs/verification.md).
All CI jobs, including dependency scans and clean installation, must pass
before merge. Human approval is required for merging and releasing.
