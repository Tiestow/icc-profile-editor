# 0002 · Verify display changes and separate preferences

**Status** Implemented for the stabilization branch.

## Context

An incorrect data home placed generated files outside GNOME's monitored folder.
Publishing bytes, registering with colord and selecting a profile are separate
operations. The application cannot commit changes across services atomically.

## Decision

Use one XDG resolver. Publish validated legacy presets and content-addressed
installation copies with exclusive hard links. Keep existing files. Save the
previous default before publication because registration can select a profile.
Retain the older restore target if a failed attempt leaves the default unchanged.

Allow directory monitoring a bounded interval with increasing lookup delays.
If necessary use [colord CreateProfileWithFd](https://www.freedesktop.org/software/colord/gtk-doc/ColorManager.html)
with normal scope and the [Mutter profile ID convention](https://github.com/GNOME/mutter/blob/main/src/backends/meta-color-profile.c).
Verify by filename, associated entry and default on a freshly identified device.
SHA-256 selects the file path. MD5 here identifies a desktop profile.

Reuse the preview lock for confirmed display changes. Invalidate superseded
work before writing, compare gamma again and retain the recovery record on
unverified restoration. Keep 20 seconds as the default. A bounded longer
interval gives time to inspect patterns without disabling automatic rollback.

## Consequences

The application needs no new dependency, privileged helper or background
service. Concurrent editors sharing a state directory cooperate. Other clients
can still change state between checks and calls. An in-flight D-Bus request
can complete after cancellation. The worker serializes rollback behind it.
A crash requires explicit recovery. A running timer cannot guarantee recovery
during a compositor or process failure. Hardware acceptance remains separate.

## ICC publication boundary

[Mutter watches file creation](https://github.com/GNOME/mutter/blob/main/src/backends/meta-color-store.c)
inside the ICC directory. Stage ICC bytes in its resolved parent and verify
them before linking. Ordinary settings and journal writes keep their own helper.

On AlreadyExists, use [FindProfileById](https://www.freedesktop.org/software/colord/gtk-doc/ColorManager.html)
and inspect [profile properties](https://www.freedesktop.org/software/colord/gtk-doc/Profile.html).
Check ownership, identity, available checksum metadata and actual bytes before
reuse. A missing temporary path cannot prove the registration is inactive or
safe to replace. Neither deleting the object nor changing its filename can
atomically exclude concurrent use. Leave recovery to the desktop session.
