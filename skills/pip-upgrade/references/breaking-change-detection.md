# Detecting Breaking Changes in Python Packages

Detailed procedure for the "research before upgrading" step in `SKILL.md`. Use this when a package
is classified `major` (or is a pre-1.0 `minor` bump) and you need to know what will actually break
before you touch the pin.

## 1. Understand PEP 440 versioning first

PEP 440 (`https://peps.python.org/pep-0440/`) is the canonical Python version spec. Unlike strict
SemVer, PEP 440 does not *mandate* that major/minor/patch carry specific compatibility guarantees —
that's a project-by-project convention — but the segment structure is fixed and matters for
comparison:

```
[N!]N(.N)*[{a|b|rc}N][.postN][.devN]
 |    |         |          |      |
 epoch release  pre-release post  dev
```

- **Release segment** (`N(.N)*`): the familiar `MAJOR.MINOR.MICRO`, e.g. `2.31.0`. Most projects
  treat the leftmost differing segment as the compatibility signal (bump in position 0 = major).
- **Epoch** (`1!2.0`): rare, used when a project needs to "reset" its versioning scheme so normal
  ordering would compare wrong. An epoch bump always sorts higher regardless of the release segment
  that follows — treat any epoch change as a major/breaking event by default.
- **Pre-releases** (`2.0.0a1`, `2.0.0b2`, `2.0.0rc1`): alpha < beta < release candidate < final.
  These sort *before* the final release they precede. `pip` and `poetry` ignore them by default
  unless you pass `--pre` / allow prereleases — don't silently pick these up in an "upgrade to
  latest" pass.
- **Post-releases** (`2.0.0.post1`): a re-packaging of the same release (fixed metadata, rebuilt
  wheel) with *no code changes*. Safe to treat as equivalent to the release it patches.
- **Dev releases** (`2.0.0.dev1`): snapshot builds, lowest sort priority, never install these for a
  production upgrade.

**Minimal comparison algorithm** (implemented from scratch in `scripts/classify_updates.py`,
no `packaging` library dependency): split the release segment into an integer tuple and compare
left to right; position of the first differing index = the bump category (index 0 → major, index 1
→ minor, index 2+ → patch). Pre/post/dev segments are parsed only to decide ordering within an
otherwise-equal release segment, not for bump classification.

## 2. Where to find real changelogs

In priority order:

1. **PyPI project page → "Release history"** (`https://pypi.org/project/<name>/#history`): lists
   every published version and upload date. Click through to each release's own page for a
   description, if the maintainer wrote one.
2. **PyPI sidebar project links** ("Changelog", "Homepage", "Source", "Documentation",
   "Issue tracker") — most well-maintained packages link a `CHANGELOG.md`/`HISTORY.rst` directly.
3. **GitHub Releases** (`https://github.com/<org>/<repo>/releases`): often more detailed than PyPI,
   with categorized "Breaking Changes" / "Deprecations" / "Features" sections for mature projects.
4. **In-repo changelog file** if GitHub Releases are sparse: `CHANGELOG.md`, `HISTORY.rst`,
   `docs/changelog.rst`, or a `news/`/`changelog.d/` fragment directory (common with
   `towncrier`-based projects like `attrs`, `pip` itself).
5. **Migration guides**: mature major-version bumps (Django, SQLAlchemy, Pydantic, Flask) usually
   ship a dedicated "Upgrading to X" doc page — search `"<package> upgrade guide site:<docs-domain>"`
   or check the docs site's version switcher.

**Read every version between current and target, not just the target.** A breaking change
introduced in an intermediate minor release (e.g. upgrading `1.2` → `1.5` skips reading `1.3` and
`1.4`'s notes) is just as real as one in the final version — PyPI's release history page lists them
all in order.

## 3. Estimate blast radius by grepping your own codebase

Once you know *what* changed (a renamed function, a removed default, a new required argument, a
changed return type), confirm whether this codebase is actually exposed:

```bash
# Direct imports of the package
grep -rn "^import <pkg>\|^from <pkg>" --include="*.py" .

# Usage of a specific symbol flagged as changed/removed in the changelog
grep -rn "<pkg>\.<symbol>\|<symbol>(" --include="*.py" .
```

Use `search_files` (the agent tool, not raw shell) for this in practice — it is faster and already
excludes `.git`/`node_modules`/etc. Cross-reference every hit against the changelog entry: a
changed function you never call is zero blast radius; a removed default argument you rely on
implicitly is high blast radius and needs a code change before the upgrade lands.

For transitive breakage (a dependency-of-a-dependency's API change leaking through your direct
dependency's public interface), check whether your direct dependency's own changelog mentions
"bumped minimum version of X" — that's the signal the transitive change is now visible to you.

## 4. Deprecation warnings as an early-warning system

Well-maintained packages deprecate before they remove: a changelog entry like
"`Foo.bar()` is deprecated, use `Foo.baz()` instead" in version `N` typically precedes an actual
removal in a later major version (often documented as "will be removed in version N+1" or similar,
project-dependent — check the specific project's own deprecation policy, don't assume a fixed
number of releases).

Practical signal-gathering, done *before* the upgrade:

- Run the current test suite with warnings surfaced: `pytest -W error::DeprecationWarning` (fails
  the build on any deprecation warning — useful for finding every call site at once) or
  `pytest -W always::DeprecationWarning -rw` (surfaces without failing, for a broader pass).
- Grep the target version's changelog for the words "deprecat", "removed", "breaking" — these are
  near-universal regardless of the project's changelog format or tooling.
- If a symbol you use is listed as deprecated in a version *older* than the one you're jumping to,
  assume it is already gone and verify directly rather than discovering it via a test failure.

## 5. When the changelog gives no actionable signal

Not every project writes careful changelogs. If release notes are terse ("Various fixes") or
missing entirely:

- Diff the package's public API surface directly: fetch the source for both versions (PyPI "Source"
  link or GitHub tags) and compare the top-level `__init__.py` exports / documented public
  functions.
- Lean harder on the test suite as the safety net (step 6 in `SKILL.md`) — run the full suite
  immediately after the isolated single-package bump, not batched with others.
- Pin the previous version as a documented, intentional decision (`# pinned: <pkg> changelog gives
  no signal, awaiting better upstream docs`) rather than guessing blind, if the risk doesn't justify
  a source diff.

## Do not fabricate specifics

Never assert a specific breaking change ("`requests` 3.0 removed X") unless you have actually read
it in that version's real changelog or release notes during this session. Generic procedural
guidance (how to find and interpret real changelogs) is reusable across every package; invented
specific claims about a real package's actual history are not just wrong, they erode trust in every
other claim this skill makes.
