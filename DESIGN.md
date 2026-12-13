# ICC Profile Editor Design System

Status: Initial Linux desktop design baseline. Numeric tokens are starting values and may be refined through implementation and review.

## 1. Design Direction

ICC Profile Editor is a standalone Linux desktop application for working with ICC profiles. Prioritize efficient use of screen space, clear hierarchy, predictable interactions, and long-session readability.

Use the following applications as conceptual references, not as pixel-perfect templates:

- Linear: restrained visual language, compact controls, typography, and information density.
- Visual Studio Code: workbench structure, split views, tabs, keyboard navigation, and panel management.
- Obsidian: hierarchical navigation and readable content surfaces.

Create a coherent, independent visual identity. Do not copy proprietary assets, branding, or exact application layouts.

## 2. Design Principles

- Desktop workbench rather than a marketing website or dashboard.
- High information density without sacrificing legibility or interaction clarity.
- Give profile content priority over application chrome.
- Prefer flat surfaces, compact lists, trees, toolbars, tabs, and subtle separators over nested cards.
- Use color to communicate meaning, selection, focus, or state, not decoration.
- Keep navigation, actions, and component behavior consistent across views.
- Provide progressive disclosure for secondary actions. Keep essential actions discoverable.
- Use empty states that explain the next available action without oversized illustrations or headings.
- Do not introduce visual elements for unavailable features as if they were functional.

## 3. Workbench Layout

Use a native desktop title bar initially. Preserve platform behavior and Wayland compatibility.

The reference workbench consists of an activity bar, a contextual sidebar, a central workspace, and a compact status bar. Provide an application menu through a suitable native or accessible mechanism without duplicating the same controls.

- Activity bar: primary navigation and settings access; use icons with accessible names and tooltips.
- Sidebar: hierarchical navigation for profile content where applicable. Support collapsing and, when appropriate, resizing.
- Workspace: primary profile content; no permanent maximum content width for the overall workbench. Apply comfortable line lengths to individual reading surfaces.
- Tabs and panel headers: identify open resources and show contextual actions. Use docking or split views when supported by approved requirements.
- Status bar: concise operational state, background activity, and version or connection information when meaningful. Do not display fabricated status.

### Initial Layout Metrics

All dimensions use logical pixels (CSS pixels for web-based implementations) and should scale with platform and application zoom.

| Element | Initial target |
| --- | --- |
| Activity bar width | 44 px |
| Sidebar default width | 248 px |
| Sidebar minimum width when expanded | 180 px |
| Toolbar or panel header height | 32–36 px |
| Tab height | 32 px |
| List and tree row height | 28–32 px |
| Status bar height | 24 px |
| Typical icon size | 16–18 px |
| Standard compact control height | 28–32 px |

Prefer a usable layout at 1280 × 720 and 1366 × 768 logical pixels. Also review at 1920 × 1080 and narrower resized windows. Do not assume a physical display resolution equals the available viewport. Collapse secondary navigation or allow content-specific scrolling instead of clipping essential controls.

## 4. Color and Themes

Support a light and a dark visual theme with semantic design tokens. Follow the system theme by default. Use one restrained blue-violet accent, with neutral chrome and clearly differentiated content surfaces.

These values are initial implementation targets, not a requirement to preserve a color that fails contrast or usability checks.

| Semantic token | Dark | Light |
| --- | --- | --- |
| `surface-app` | `#16181D` | `#F5F6F8` |
| `surface-sidebar` | `#1B1E24` | `#EEF0F3` |
| `surface-panel` | `#1F2229` | `#FFFFFF` |
| `surface-raised` | `#282C35` | `#FFFFFF` |
| `surface-hover` | `#2A2E38` | `#E4E7ED` |
| `surface-selected` | `#303B55` | `#E0E7FA` |
| `border-subtle` | `#353944` | `#D5D9E1` |
| `control-border` | `#9099AA` | `#626C7D` |
| `text-primary` | `#E7E9EF` | `#20242D` |
| `text-secondary` | `#A6ADBB` | `#545D6E` |
| `text-muted` | `#9099AA` | `#626C7D` |
| `accent` | `#A0B4F5` | `#4258B5` |
| `accent-solid` | `#536BC9` | `#4258B5` |
| `on-accent-solid` | `#FFFFFF` | `#FFFFFF` |
| `focus-ring` | `#A0B4F5` | `#4258B5` |
| `success` | `#65C99A` | `#176B44` |
| `warning` | `#E5B567` | `#805500` |
| `error` | `#F08C91` | `#A8323E` |

Keep application theme colors separate from profile data and any color-managed visualization. Use subtle borders for decorative surface separation. Interactive controls, focus indicators, and meaningful boundaries need sufficient non-text contrast. Verify actual foreground/background combinations, including selected, hovered, disabled, and error states. Use text or icons alongside status colors.

Do not use gradients, glassmorphism, neon effects, or extensive shadows. Reserve shadows for overlays that need visible separation.

## 5. Typography

Use a local system sans-serif stack. Prefer Inter only if it is available locally or bundled with appropriate licensing. Do not load remote fonts. Use a system monospace stack for technical content such as identifiers and numerical values.

| Role | Initial size / line height |
| --- | --- |
| Compact metadata | 12 / 16 px |
| Navigation and controls | 13 / 18 px |
| Standard UI text | 14 / 20 px |
| Panel title | 14 / 20 px, semibold |
| View heading | 18 / 24 px, semibold |
| Extended reading content | 15–16 / 23–26 px |

Avoid oversized page titles, excessive font weights, and long blocks of uppercase text. Keep technical values readable and allow content-specific scrolling where needed.

## 6. Spacing and Shape

Use a compact spacing scale: 4, 8, 12, 16, 20, 24, and 32 px. Smaller values are appropriate for icon alignment and separators. Use 4–6 px corner radii for controls, 6–8 px for menus and dialogs, and square or subtly rounded workbench surfaces. Avoid pill-shaped buttons unless the semantics warrant them.

Prefer consistent alignment and spacing over visible containers. Avoid unnecessary whitespace between related items.

## 7. Components and Interaction

- Buttons: compact icon or text controls with clear hover, focus, active, and disabled states. Reserve filled primary buttons for important actions.
- Lists and trees: predictable indentation, selected-row styling, disclosure controls, and keyboard navigation.
- Toolbars: group related actions and avoid repeating the same command in multiple places without a reason.
- Tabs: clear active state; support overflow, closing, and keyboard interaction when the underlying workspace supports them.
- Menus and dialogs: compact, accessible, and dismissible with Escape where appropriate. Confirm destructive actions when necessary.
- Forms: persistent labels, inline validation, and clear recovery instructions.
- Icons: use one consistent icon family, consistent with the application and platform. Provide accessible labels for icon-only buttons.
- Notifications: distinguish actionable errors from routine status updates. Avoid unnecessary transient success notifications.
- Loading and long-running operations: preserve layout stability, provide visible progress or activity where meaningful, and expose cancellation for supported operations.
- Animations: minimal, generally 100–150 ms for short feedback. Respect reduced-motion preferences. Do not animate routine panel resizing or introduce ornamental movement.

## 8. Accessibility and Input

- Support keyboard navigation, visible focus, meaningful accessible names, and logical focus order.
- Follow WCAG 2.2 AA contrast targets for relevant text and interactive components.
- Keep interactive targets usable. Compact controls should generally be at least 24 × 24 logical px; provide appropriate spacing and larger targets where needed.
- Preserve platform accessibility and zoom behavior. Do not disable text selection in readable profile content.
- Do not rely on color alone to communicate selection, errors, or status.
- Respect system preferences, including reduced motion and theme selection.
- Prefer native or proven accessible interaction patterns over custom controls without a clear need.

## 9. Implementation Guidelines

- Define semantic design tokens in a shared theme layer. Avoid repeated hard-coded visual values in feature components.
- Reuse components and patterns when actual repetition warrants extraction.
- Keep visual design independent of toolkit-specific privileges and business logic.
- Choose UI tooling through the approved architecture process.
- Do not introduce a separate design skill, design platform, remote font service, or unnecessary dependency solely to implement this document.
- Use English for UI text and all design artifacts.
- Follow installed Addy Osmani engineering skills for implementation, testing, accessibility, and review.
- This document defines visual direction, not an expansion of the approved development scope.

## 10. Design Review Criteria

- The application has a coherent, compact, desktop-oriented workbench.
- Navigation, sidebar, workspace, menu access, and status bar behave according to the approved application scope.
- Light and dark theme tokens are consistent, and system theme selection works.
- The layout remains usable at representative desktop viewport sizes, including 1280 × 720.
- Keyboard navigation, focus indicators, accessible names, and representative contrast combinations are verified.
- Empty states are useful and no unavailable feature is represented as functional.
- Review representative screenshots of the actual application in both themes. Verify native window behavior, scaling, and accessibility on the target Wayland environment where relevant.
- Existing security boundaries and applicable regression checks remain intact.

Update this document when the project owner approves meaningful design changes. Record significant architectural decisions in the appropriate ADR rather than duplicating engineering workflows here.
