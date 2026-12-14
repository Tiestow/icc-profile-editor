# Security policy

## Supported versions

During preparation, 0.1.0 is the only release candidate. Report issues
against the current candidate or the latest published version when available.
No older release line has a separate support commitment.

## Report privately

Use **Security → Report a vulnerability** on
[GitHub](https://github.com/Tiestow/icc-profile-editor/security) when available.
If the button is missing, open a public issue asking only for a private
reporting channel. Withhold technical details and attachments until one exists.

Include the version or commit, installation method, distribution, Python and
library versions, desktop session, minimal steps, expected behavior, actual
impact and any recovery attempted. Describe malformed ICC inputs using a
minimal synthetic example if safe. Avoid opening a suspect file again or
applying it to a display.

For failed rollback, note whether preview or default activation was in use
and what happened at timeout. Preserve journals locally, verify a known-good
default in GNOME Color and follow the [recovery guide](docs/guide.md#troubleshooting).

Do not post original profiles, raw journals, credentials, personal paths,
serial numbers, EDID data, device IDs or unredacted logs and screenshots.

## Repository administration

Before publication, the owner should plan to enable
[private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/working-with-repository-security-advisories/configuring-private-vulnerability-reporting-for-a-repository).
GitHub offers it on public repositories. Enable it as soon as visibility
allows and verify that the reporting button appears.
