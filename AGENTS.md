# ICC Profile Editor Development

## Project Scope

This repository is for a standalone Linux ICC Profile Editor. Use approved application requirements and architectural decisions as they become available. Implementation, technology selection, and dependency installation require separate task scope.

## Engineering Workflows

Use the installed Addy Osmani engineering skills as the default development methodology. Use [using-agent-skills](docs/engineering/skills/using-agent-skills/SKILL.md) to select applicable skills. Read each selected `SKILL.md` and any relevant references. Resolve upstream paths of the form `skills/<name>/SKILL.md` under `docs/engineering/skills/`.

| Activity | Installed skill |
| --- | --- |
| Specification and planning | `spec-driven-development`, `planning-and-task-breakdown` |
| Implementation | `incremental-implementation` |
| Branches, worktrees, commits, and integration | `git-workflow-and-versioning` |
| Testing and debugging | `test-driven-development`, `debugging-and-error-recovery` |
| Documentation and decisions | `documentation-and-adrs` |
| Security and review | `security-and-hardening`, `code-review-and-quality` |
| Releases | `git-workflow-and-versioning`, `shipping-and-launch` |

Follow the upstream trunk-based Git workflow with short-lived branches. Do not introduce a permanent `develop` branch or perform destructive Git operations.

Explicit user instructions govern the task. Approved project decisions and requirements govern product scope and architecture. The upstream skills govern engineering workflows. Document any necessary workflow deviation with the concrete project requirement that justifies it. Surface unresolved architecture conflicts before implementing affected changes.

The installed upstream skills come from [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/e997ac5b9a74eab332d5e9793bb38a38c8cfdd74), version 0.6.18. See the [MIT license](docs/engineering/LICENSE).

Use the [Definition of Done](docs/engineering/references/definition-of-done.md) alongside task acceptance criteria. For documentation-only changes, verify the artifacts and applicable repository checks. For application changes, verify behavior through the normal entry point and run the applicable tests, build, and lint checks.

Carry work through validation and recover from routine failures autonomously. State material assumptions and clarify unresolved conflicts that affect scope, architecture, or irreversible actions. Continue independent work where possible. Delegate only when authorized. Preserve human approval before merging or releasing.

Treat stack-specific examples, commands, and tooling in the imported skills as conditional on the approved architecture and task. Follow the [engineering guide](docs/engineering/README.md) for native desktop adaptations and reference resolution.

## Extended memory benchmarks

Run extended memory benchmarks only on explicit request or to investigate a specific memory regression. Keep long-cycle and large-session workloads out of routine development, regression testing, implementation audits, and branch integration. Standard test, build, lint, packaging, and integration commands must keep these workloads out of their execution paths. For routine memory-related verification, use a short functional test that exercises the affected behavior.

## Project Language

Use English for all project artifacts, including code, comments, documentation, UI strings, logs, tests, issues, pull requests, and commits. Use the project owner’s requested language for conversation.


## Design System

Read and follow the root-level [DESIGN.md](DESIGN.md) before implementing, modifying, or reviewing user interface components.

Treat `DESIGN.md` as the project's source of truth for visual design, layout, typography, information density, interaction patterns, and accessibility.

Use the installed Addy Osmani engineering skills for implementation and review.

Do not introduce additional design skills or unrelated visual conventions.

Keep the design system consistent across development phases. Obtain approval before making significant changes to the established design direction.
