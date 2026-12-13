# Engineering Standards

[AGENTS.md](../../AGENTS.md) defines project scope, workflow precedence, language, and how to select a skill. [DESIGN.md](../../DESIGN.md) defines the visual direction and design tokens.

## Local references

- [Skill selection](skills/using-agent-skills/SKILL.md) and [Definition of Done](references/definition-of-done.md)
- [Architecture decisions and documentation](skills/documentation-and-adrs/SKILL.md), [interface design](skills/api-and-interface-design/SKILL.md), and [incremental implementation](skills/incremental-implementation/SKILL.md)
- [Git workflow](skills/git-workflow-and-versioning/SKILL.md), including short-lived branches, atomic commits, and descriptive English commit messages
- [Test patterns](references/testing-patterns.md), [security checklist](references/security-checklist.md), [performance checklist](references/performance-checklist.md), and [observability checklist](references/observability-checklist.md)
- [Accessibility auditor](agents/accessibility-auditor.md) and [accessibility checklist](references/accessibility-checklist.md)

Paths beginning with `skills/` resolve from this directory. Skill-relative resources resolve from the individual skill directory. Shared skill references point to their canonical copies in [references/](references/). Helper scripts remain in their skill directories and run only for an applicable, authorized task.

## Linux desktop application

Record significant architecture and tooling decisions as ADRs. Preserve clear boundaries between UI, domain behavior, and platform or file operations. Define and validate interfaces at trust boundaries, including files and metadata supplied by users. Keep privileges narrow, protect local data, and avoid sending profile contents or sensitive paths to diagnostic destinations without explicit authorization.

Verify the normal desktop entry point and the relevant failure paths. Exercise filesystem and platform boundaries with representative inputs once implemented. Use native toolkit accessibility inspection and manual keyboard and screen-reader testing for native surfaces. Browser automation and HTML-specific checks apply to web surfaces. Web services, databases, telemetry infrastructure, particular toolchains, and deployment workflows depend on approved requirements. Security investigations and delegated review are subject to the active task authorization and environment rules.

## Import record

Engineering guidance derives from [Addy Osmani’s agent-skills 0.6.18](https://github.com/addyosmani/agent-skills/tree/e997ac5b9a74eab332d5e9793bb38a38c8cfdd74). See the [MIT license](LICENSE).

- Adapted root AGENTS.md and DESIGN.md. Preserved workbench guidance, typography and layout metrics, interaction states, accessibility, and the light and dark palette. Added the reusable control-border token from the source workbench stylesheet. Removed roadmap sequencing and framework-specific design mandates.
- Imported the upstream engineering skills, agent persona, scripts, reference checklists, and MIT license from .agents. Adapted the auditor for Linux and corrected its references. Consolidated identical shared references using relative links.
- Excluded the application-specific development skill, source README, phase reports, and architecture decisions as product and implementation records. Retained reusable engineering principles in the guidance above.
- Excluded application source, feature styles, tests, fixtures, benchmarks, packaging, and project/toolchain configuration. Those files implement or verify application behavior and its Electron, Node, package-manager, persistence, and packaging choices.
- Application requirements, architecture, toolchain, and release packaging remain open.
