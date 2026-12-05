# BuildLog Build Log

This is the build log for BuildLog.

**Stop!** Before contributing to this file, **read and understand**
`BuildLogGuidelines.md`. Reading `BuildLogGuidelines.md` also explains how to
interpret this file.

## Current State

### Baseline

`uv`-packaged Python project `buildlog` with a working `buildlog init` command.
`uv run pytest` passes (22 passed); the interactive prompts have no automated
tests. The bundled guidelines are at version 2; the root copy is still at
version 1. Agents can install BuildLog into a project by following `INSTALL.md`;
that procedure has not yet been tested by an agent end to end.

### Living Docs

- [README.md](README.md) — Install options, usage of `buildlog init`, and
  development commands.
- [INSTALL.md](INSTALL.md) — Procedure for agents that install BuildLog into a
  project.
- [AGENTS.md](AGENTS.md) — Instructions for agents working on this repository
  (`CLAUDE.md` imports it).
- [src/buildlog/templates/BuildLogGuidelines.md](src/buildlog/templates/BuildLogGuidelines.md)
  — Source of truth for the build log rules that `buildlog init` writes out.

### Active Open Questions

- **Q-001**: Do we build a TUI view?
- **Q-006**: Should `INSTALL.md` and the README install from release tags
  (for example, `v0.1.0`) instead of `main`?

### Next Steps

- Decide when to copy guidelines version 2 to the root `BuildLogGuidelines.md`.
- Test the agentic install: in a new project, ask an agent to "install
  https://github.com/zparmley/BuildLog" and record friction.
- Install the tool globally (`uv tool install .`) and run `buildlog init` in a
  new empty directory to test the intended workflow end to end.
- Add tests for the interactive prompt flow in `src/buildlog/cli.py`.
- Clean up the `--help` output in `buildlog init` (`<bool>` and `<list[str]>`
  metavars).

## 2026-11-28.0 Generalize build log guidelines and build `buildlog init`

Author: zparmley, claude-code/claude-opus-5-5
Areas: project-setup, docs, guidelines, cli, templates

### Summary

Generalized `BuildLogGuidelines.md` from an earlier project so it applies to
any project, and added an agent workflow and initial-entry rules. Turned the
directory into the `buildlog` Python package and built `buildlog init`, a CLI
that asks questions and writes `BuildLogGuidelines.md` and a rendered
`BuildLog.md`. This `BuildLog.md` is the output of the first test run of
`buildlog init`, edited afterward to record the session.

### Outcomes

- Generalized `BuildLogGuidelines.md`: removed all references to real projects
  and people, and added these sections:
  - `Agent Workflow`: the session start, during-session, and session end
    procedure for agents.
  - `Initial Entry`: conventions for the first entry in a new build log.
  - A required `## Current State` block with `Baseline`, `Living Docs`,
    `Active Open Questions`, and `Next Steps` subsections.
- Scaffolded the `buildlog` package with `uv init --package`. The `buildlog`
  console script points to `buildlog.cli:app`.
- Implemented `buildlog init`:
  - Interactive mode prompts for every value not passed as a flag, then shows
    a preview and asks before writing.
  - Non-interactive mode (`--no-input`, or stdin is not a TTY) requires
    `--name` and `--description` only.
  - `--dry-run` prints `BuildLog.md` without writing. `--force` overwrites
    existing files.
- Generated this `BuildLog.md` with `buildlog init` (first test run).
- Verification: `uv run pytest` passes (9 passed, 0 failed). The human tested
  the interactive mode manually once. Nothing is committed yet.

### Decisions

- **D-001**: Use Python, packaged with `uv init --package` as `buildlog` — The
  package provides a `buildlog` console script and ships the templates as
  package data.
- **D-002**: `buildlog init` is a CLI that asks questions to fill a template —
  A CLI is the least work and coding agents can run it. (Rejected for now:
  TUI, GUI; see Q-001)
- **D-003**: `buildlog init` accepts a flag for every question — Agents can run
  the command non-interactively. Non-interactive mode also starts when stdin is
  not a TTY.
- **D-004**: Render `BuildLog.md` from a Jinja2 template
  (`src/buildlog/templates/BuildLog.md.j2`) — Jinja2 omits empty sections and
  repeats list items natively. (Rejected: plain `{placeholder}` search and
  replace in `BuildLog.template.md`, which cannot omit empty sections)
- **D-005**: Use Typer for flags and questionary for prompts — Typer gives
  Rich-formatted help, and questionary gives a good interactive experience.
- **D-006**: Bundle a single copy of each template in
  `src/buildlog/templates/` — `buildlog init` must ship the templates, and one
  copy prevents drift.
- **D-007**: Make the `## Current State` block required in every `BuildLog.md`
  — Agents get a reliable snapshot of the project before they read entries.
- **D-008**: At session start, agents read every entry when the log has 10
  entries or fewer, then report a plan and wait for the human to confirm before
  changing files — The human keeps control of the session goals.

### Findings

- `uv init` has no `--project` flag. `uv init --package` creates the `src/`
  layout and a console script, and also runs `git init`.
- With `trim_blocks`, a `{% endfilter %}` line consumes its newline, and the
  `para` filter strips trailing newlines. `BuildLog.md.j2` therefore needs an
  extra blank line after each `{% filter %}` block.
- The `item` filter in `src/buildlog/render.py` must wrap the list marker
  together with the text. Wrapping the text alone produced 87-column lines when
  the marker was `- **Q-001**: `.
- First test run on this repo exposed gaps in the template defaults:
  - The default next step ("Review the initial concept with the agent...") did
    not fit a repo that already had code.
  - `buildlog init` writes `Initial Concept` text unwrapped and unchanged (see
    Q-003).
  - The `Decisions` prompt cannot enforce a rationale. Decisions entered
    without one do not meet `BuildLogGuidelines.md`.
- `CliRunner` stdin is not a TTY, so the tests in `tests/test_init.py` only
  exercise non-interactive mode.
- The project directory was renamed from `BuildLogGuidelines` to `BuildLog`
  during the session. The existing `.venv` kept working after `uv sync`.

### Open Questions

- **Q-002**: How should the root `BuildLogGuidelines.md` stay in sync with
  `src/buildlog/templates/BuildLogGuidelines.md`? The root copy is the output of
  `buildlog init`; options include a test that asserts the files match, or a
  symlink.
- **Q-003**: Should `buildlog init` wrap or normalize the free-form
  `Initial Concept` text, given that the text is Markdown?
- **Q-004**: Should `buildlog init` use different defaults (baseline, next
  steps, outcomes wording) when the target directory already contains a
  project?

### Next Steps

- Make the first commit.
- Install the tool globally (`uv tool install .`) and run `buildlog init` in a
  new empty directory to test the intended workflow end to end.
- Add tests for the interactive prompt flow in `src/buildlog/cli.py`.
- Clean up the `--help` output in `buildlog init` (`<bool>` and `<list[str]>`
  metavars).

### Changelog

- `src/buildlog/templates/BuildLogGuidelines.md` — Generalized build log rules;
  source of truth for the guidelines that `buildlog init` writes.
- `src/buildlog/templates/BuildLog.md.j2` — Jinja2 template for the initial
  `BuildLog.md`; replaced `BuildLog.template.md`.
- `src/buildlog/render.py` — `InitAnswers`, `render_buildlog`, and
  `write_project`; the `para` and `item` wrapping filters.
- `src/buildlog/cli.py` — Typer app and the `init` command with questionary
  prompts.
- `tests/test_init.py` — Render and non-interactive CLI tests.
- `README.md` — Usage and development notes.
- `BuildLogGuidelines.md`, `BuildLog.md` — Written by the first test run of
  `buildlog init`; `BuildLog.md` edited afterward to record this session.

### Additional Details

#### Initial Concept

A set of guidelines and a standard format for a project's build log. The build
log serves as a living document to track the inception, concepts, and build of
a project. Running `buildlog init` initializes a build log.

#### User Story 1

The exploratory user story below illustrates the intended utility of BuildLog
as envisioned during this first session. Do not treat this user story as a
fixed specification.

1. The user enters an empty directory named `MyProject`.
2. The user runs `buildlog init --name MyProject`.
3. `buildlog init` prompts the user with questions about the project and its
   current state.
4. `buildlog init` writes `BuildLog.md` to `MyProject/` with details about
   `MyProject`.
5. `buildlog init` writes `BuildLogGuidelines.md` to `MyProject/`.

## 2026-11-28.1 Wrap the initial concept and add existing-project defaults

Author: zparmley, claude-code/claude-opus-5-5
Areas: cli, templates, guidelines

### Summary

Resolved Q-002, Q-003, and Q-004 from the previous session. `buildlog init`
now wraps the `Initial Concept` Markdown to 80 columns and uses different
defaults when the target directory already contains a project. The guidelines
now allow more than one author per entry.

### Outcomes

- `buildlog init` wraps `Initial Concept` paragraphs and list items to 80
  columns. Fenced and indented code, headings, block quotes, tables, and
  horizontal rules stay unchanged.
- `buildlog init` detects an existing project and changes these defaults:
  - The baseline lists the top-level contents (up to 12 entries) and states
    that the verification status is not yet recorded.
  - The summary says the build log was added to an existing project.
  - An existing `README.md` is listed under `Living Docs`.
  - The default next step is to review the existing project.
- The non-interactive warning about a non-empty directory is removed; the new
  default baseline is accurate.
- `BuildLogGuidelines.md` allows a comma-separated `Author` list, human first.
  The root copy was updated to match the bundled template.
- Updated the `Author` line of entry `2026-11-28.0` at the human's request.
- Verification: `uv run pytest` passes (16 passed, 0 failed). The interactive
  prompts were not tested in this session.

### Decisions

- **D-009**: Do not keep a project's `BuildLogGuidelines.md` in sync with the
  bundled template — A project built with older guidelines stays valid when
  the template changes. (Resolves Q-002)
- **D-010**: Wrap the `Initial Concept` with a Markdown-aware wrapper
  (`wrap_markdown` in `src/buildlog/render.py`) — Long unwrapped lines broke
  the 80-column style of the log. (Rejected: leave the text unchanged;
  `textwrap.fill` on the whole text, which breaks lists and code; Resolves
  Q-003)
- **D-011**: Treat a directory as an existing project when it has any visible
  top-level entry other than the `buildlog init` output files — Hidden entries
  such as `.git` or `.python-version` alone do not make a project. (Resolves
  Q-004)
- **D-012**: The `Author` line lists every contributor, human first — Most
  sessions are joint human and agent work.

### Findings

- `wrap_markdown` leaves a whole block unchanged when any non-list line in the
  block looks like code, a heading, a quote, or a table. A side effect: list
  continuation lines indented 4 or more spaces keep the block unwrapped.
- A git commit ref is a poor guidelines version marker: a wheel installed from
  PyPI has no ref, and a new repo may have no commits. Each project already
  holds the full text of its guidelines version, so an agent can migrate by
  diffing that copy against the bundled template. Only a version label is
  missing (see Q-005).

### Open Questions

- **Q-005**: Should `BuildLogGuidelines.md` carry a `Guidelines version: N`
  line, so agents can tell which version a project uses and migrate it? A
  `buildlog upgrade` command could come later.

### Next Steps

- Answer Q-005.
- Make the first commit.
- Install the tool globally (`uv tool install .`) and run `buildlog init` in a
  new empty directory to test the intended workflow end to end.
- Add tests for the interactive prompt flow in `src/buildlog/cli.py`.
- Clean up the `--help` output in `buildlog init` (`<bool>` and `<list[str]>`
  metavars).

### Changelog

- `src/buildlog/render.py` — Added `wrap_markdown`, `scan_directory`,
  `default_baseline`, and `default_next_step`; `InitAnswers` gained
  `existing_entries`.
- `src/buildlog/templates/BuildLog.md.j2` — Existing-project summary wording
  and `README.md` living doc.
- `src/buildlog/cli.py` — Scans the target directory; the author prompt and
  `--author` accept a comma-separated list.
- `src/buildlog/templates/BuildLogGuidelines.md`, `BuildLogGuidelines.md` —
  Multi-author `Author` rule.
- `tests/test_init.py` — Tests for concept wrapping, directory scanning, and
  existing-project defaults.
- `README.md` — Documented the existing-project defaults and concept wrapping.

## 2026-11-28.2 Add a guidelines version line and audit for a public repo

Author: zparmley, claude-code/claude-opus-5-5
Areas: guidelines, project-setup, security

### Summary

Added a `Guidelines version: 1` line to `BuildLogGuidelines.md`, resolving
Q-005. Audited every file that the first commit would include for personal
data, secrets, and machine-specific content, and hardened `.gitignore` before
the repository goes public.

### Outcomes

- `BuildLogGuidelines.md` starts with `Guidelines version: 1`. The
  `This document` rule explains how to migrate by diffing against a newer
  version. The root copy matches the bundled template.
- Audit result: no secrets, credentials, private package indexes, absolute
  local paths, or references to other projects in the files to be committed.
  `BuildLog.md` contains no personal data other than the handle `zparmley`.
- Hardened `.gitignore` (see Changelog).
- Made the first commit.
- Verification: `uv run pytest` passes (17 passed, 0 failed).

### Decisions

- **D-013**: Mark the guidelines version with a `Guidelines version: N` line in
  `BuildLogGuidelines.md` — Each project already holds the full text of its
  guidelines version, so an agent can migrate by diffing that copy against a
  newer one. (Rejected: a git commit ref, which wheels and new repos lack; a
  version line in `BuildLog.md`, which duplicates the guidelines file;
  Resolves Q-005)
- **D-014**: Keep the human's real name and email in the git commit identity
  and in `pyproject.toml` `authors` — The human's identity is already public
  through other projects. Do not flag these as personal data in future audits.
  (Rejected: the handle `zparmley` only, with a GitHub `noreply` email)

### Findings

- Git writes `user.name` and `user.email` into every commit, so a commit
  identity becomes public on push even when no file contains it (see D-014).
- No global git excludes file is configured on this machine, so OS files such
  as `.DS_Store` were not ignored before this session.
- `uv.lock` resolves only from `https://pypi.org/simple` and is safe to commit.

### Next Steps

- Install the tool globally (`uv tool install .`) and run `buildlog init` in a
  new empty directory to test the intended workflow end to end.
- Add tests for the interactive prompt flow in `src/buildlog/cli.py`.
- Clean up the `--help` output in `buildlog init` (`<bool>` and `<list[str]>`
  metavars).

### Changelog

- `src/buildlog/templates/BuildLogGuidelines.md`, `BuildLogGuidelines.md` —
  Added `Guidelines version: 1` and the migration note.
- `tests/test_init.py` — Test that the bundled guidelines carry a version line.
- `.gitignore` — Added secrets (`.env*`, keys), agent-local files
  (`.claude/settings.local.json`, `CLAUDE.local.md`), test and lint caches,
  editor files, and OS files.

## 2026-11-28.3 Add the agentic install path and `--living-doc`

Author: zparmley, claude-code/claude-opus-5-5
Areas: install, docs, cli, templates

### Summary

Added a second install path: a human asks a coding agent to "install
https://github.com/zparmley/BuildLog", and the agent follows `INSTALL.md`.
Added `AGENTS.md` for agents working on this repository, install sections in
`README.md`, and a repeatable `--living-doc` flag so agents can list existing
docs through `buildlog init`.

### Outcomes

- `INSTALL.md` defines the agent install procedure:
  - Read the guidelines, infer values from the project, and ask the human once
    for the rest.
  - Write the files with `uvx --from git+https://github.com/zparmley/BuildLog
    buildlog init --no-input` (dry run first), or manually if `uv` is missing.
  - Add a "read the build log" section to the project's agent instruction file,
    asking first if the file exists.
  - Never overwrite `BuildLog.md`, copy the guidelines byte for byte, and do
    not commit.
- `README.md` has `Install` sections (agent and CLI) and a note that directs
  agents to `INSTALL.md`.
- `AGENTS.md` separates installers (go to `INSTALL.md`) from agents working on
  this repository (build log, layout, rules, commands). `CLAUDE.md` imports
  `AGENTS.md` so Claude Code reads it.
- `buildlog init --living-doc PATH=description` (repeatable) lists living docs
  in `Current State`. An existing `README.md` is still listed automatically
  unless given. The CLI warns when a listed path does not exist.
- Verified that `uvx --from git+https://github.com/zparmley/BuildLog buildlog`
  runs from GitHub and that the raw guidelines URL serves the file. Ran the
  documented `INSTALL.md` command against a scratch project.
- Verification: `uv run pytest` passes (21 passed, 0 failed). No agent has run
  `INSTALL.md` end to end yet.

### Decisions

- **D-015**: Put the agent install procedure in `INSTALL.md`, and direct
  agents to it from `README.md` and `AGENTS.md` — An agent asked to install a
  repository reads the README first. `AGENTS.md` conventionally addresses
  agents working in the repository itself, so install steps there could make
  an agent "install" into this repository. (Rejected: install steps in
  `AGENTS.md`; install steps inline in `README.md`)
- **D-016**: The agent install prefers `buildlog init --no-input` through
  `uvx`, with a manual fallback — The CLI produces consistent, guideline-
  conformant output; the agent only supplies values.
- **D-017**: The install adds a "read the build log" section to the target
  project's agent instruction file, asking first if the file exists — Without
  the pointer, the human must direct every future session to the log.
- **D-018**: `INSTALL.md` and the README install from `main` for now (see
  Q-006).

### Findings

- `README.md` had a broken shell example: a comment after a line-continuation
  backslash (`--no-input \    # ...`) ends the command early. Fixed by
  moving the comments out of the code block.
- Web-reading agent tools often summarize or convert pages, which would
  corrupt a "verbatim" copy of `BuildLogGuidelines.md`. `INSTALL.md` requires
  `uvx` or a raw download such as `curl`.

### Open Questions

- **Q-006**: Should `INSTALL.md` and the README install from release tags
  (for example, `v0.1.0`) instead of `main`?

### Next Steps

- Test the agentic install: in a new project, ask an agent to "install
  https://github.com/zparmley/BuildLog" and record friction.
- Install the tool globally (`uv tool install .`) and run `buildlog init` in a
  new empty directory to test the intended workflow end to end.
- Add tests for the interactive prompt flow in `src/buildlog/cli.py`.
- Clean up the `--help` output in `buildlog init` (`<bool>` and `<list[str]>`
  metavars).

### Changelog

- `INSTALL.md` — New: agent install procedure.
- `AGENTS.md`, `CLAUDE.md` — New: instructions for agents working on this
  repository; `CLAUDE.md` imports `AGENTS.md`.
- `README.md` — `Install` sections, agent note, `--living-doc` example, fixed
  shell example.
- `src/buildlog/render.py` — `LivingDoc`, `parse_living_doc`,
  `resolve_living_docs`; `InitAnswers.living_docs`.
- `src/buildlog/templates/BuildLog.md.j2` — `Living Docs` renders the
  `living_docs` list.
- `src/buildlog/cli.py` — `--living-doc` flag, living-doc prompt, and missing
  path warning.
- `tests/test_init.py` — Living-doc rendering and CLI tests.

## 2026-12-05.0 Add compaction rules to the guidelines

Author: zparmley, claude-code/claude-opus-5-5
Areas: guidelines, templates

### Summary

Added a `Compaction` section to the bundled `BuildLogGuidelines.md` and raised
it to `Guidelines version: 2`. When `BuildLog.md` has more than 40 entries,
agents move all but the 10 most recent entries to `docs/BuildLogArchive.md` and
update links that point to the moved entries. The root `BuildLogGuidelines.md`
stays at version 1 at the human's request.

### Outcomes

- The bundled guidelines define compaction:
  - Trigger: more than 40 entries. Keep the 10 most recent; archive the rest,
    including the initial entry.
  - Timing: at session end, after the new entry is appended, and only when the
    human confirms. `Session End` now includes this check.
  - Only entries move. The title, preamble, and `## Current State` stay
    unchanged.
  - Before moving entries, graduate durable content and copy unresolved
    `Q-NNN` to `Active Open Questions`.
  - Moved entries keep their text; relative links in them are rewritten for
    `docs/` (for example, `README.md` becomes `../README.md`).
  - Links to moved entries in tracked files are rewritten to point to
    `docs/BuildLogArchive.md`. Plain-text IDs need no change.
- The append-only rule has one exception: compaction.
- The single archive file `docs/BuildLogArchive.md` replaces the earlier
  per-quarter `docs/archive/BuildLog-YYYY-QN.md` suggestion.
- Verification: `uv run pytest` passes (22 passed, 0 failed).

### Decisions

- **D-019**: Compact when `BuildLog.md` has more than 40 entries, keeping the
  10 most recent — 10 entries match the Session Start threshold for reading
  every entry. (Rejected: the earlier vague "30–50 sessions" rule)
- **D-020**: Use one archive file, `docs/BuildLogArchive.md`, appended in
  chronological order — One fixed path is easy for agents to find and search.
  (Rejected: per-quarter files in `docs/archive/`)
- **D-021**: Compact at session end, after the entry is appended, and only
  when the human confirms — Compaction is a large edit and the human keeps
  control. (Rejected: automatic compaction; compaction at session start)
- **D-022**: Archive the initial entry like any other entry — The project
  brief in that entry must graduate to living docs anyway.
- **D-023**: Do not add the archive to `Living Docs` during compaction — The
  human asked that everything except entries stay unchanged, and the archive is
  episodic memory, not living documentation.
- **D-024**: Do not copy guidelines version 2 to the root
  `BuildLogGuidelines.md` in this session — The human's choice. This repository
  follows version 1 until the root copy is updated.

### Findings

- Moving an entry from the repository root to `docs/` breaks relative links in
  that entry. Heading anchors do not change, so links to moved entries only
  need a new file path.

### Next Steps

- Decide when to copy guidelines version 2 to the root `BuildLogGuidelines.md`.
- Test the agentic install: in a new project, ask an agent to "install
  https://github.com/zparmley/BuildLog" and record friction.
- Install the tool globally (`uv tool install .`) and run `buildlog init` in a
  new empty directory to test the intended workflow end to end.
- Add tests for the interactive prompt flow in `src/buildlog/cli.py`.
- Clean up the `--help` output in `buildlog init` (`<bool>` and `<list[str]>`
  metavars).

### Changelog

- `src/buildlog/templates/BuildLogGuidelines.md` — Added `## Compaction`;
  updated the append-only rule, `Archive` rule, `Session Start`, and
  `Session End`; version 2.
- `tests/test_init.py` — `test_guidelines_define_compaction`.
