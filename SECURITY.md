# Security Policy

## Scope

UpgradePath is a library of markdown skill files and small helper scripts
(bash/Python, stdlib only) that an AI coding agent reads and executes on a
user's own machine against the user's own dependency manifests. There is no
server component, no network service, and no credential handling in this
repo.

Realistic risk areas:

- A `scripts/*.sh` or `scripts/*.py` helper containing a command-injection
  bug when handling repo paths or package names.
- A `SKILL.md` instructing an agent to run an unsafe command (e.g. piping an
  unreviewed remote script into a shell, force-pushing, or disabling
  lockfile integrity checks) without a clear warning.
- A `test-fixtures/` file that isn't actually inert (e.g. a postinstall
  script) — fixtures in this repo are static manifests only and must stay
  that way.

## Reporting a vulnerability

Please do **not** open a public issue for a security concern. Instead, open
a [GitHub Security Advisory](../../security/advisories/new) on this
repository, or contact the maintainers privately via the email listed on the
GenOS Team profile. Include:

- The affected file/skill and the exact instruction or code path.
- A minimal reproduction (what an agent following the skill would do).
- The impact you're concerned about.

We aim to acknowledge reports within 5 business days and to ship a fix or
mitigation within 30 days for confirmed issues, given the project's volunteer
maintenance model.

## Supported versions

Only the latest `main` branch is supported. There are no tagged LTS releases
yet.
