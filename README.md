# buildlog

Initialize a project with an agent-oriented build log: `BuildLogGuidelines.md`
(the rules) and `BuildLog.md` (the log, seeded with an initial entry). Point a
coding agent at both files to start a session.

> **Coding agents:** if a human asked you to install BuildLog into a project,
> follow [INSTALL.md](INSTALL.md).

## Install

### With a coding agent

In your project, ask your coding agent:

```text
Please install https://github.com/zparmley/BuildLog
```

The agent follows [INSTALL.md](INSTALL.md): it infers what it can from your
project (name, description, current state, existing docs), asks you once for
the rest (goals, decisions, open questions, the first session's goal), writes
`BuildLogGuidelines.md` and `BuildLog.md`, and adds a pointer to the build log
in your agent instruction file (`AGENTS.md` or `CLAUDE.md`).

### As a CLI

Requires [uv](https://docs.astral.sh/uv/).

```sh
# Run once, without installing:
uvx --from git+https://github.com/zparmley/BuildLog buildlog init

# Or install the `buildlog` command:
uv tool install git+https://github.com/zparmley/BuildLog
```

## Usage

Interactive: prompts for anything not passed as a flag.

```sh
buildlog init
```

Non-interactive: flags only. This mode is also used when stdin is not a TTY.

```sh
buildlog init --no-input \
  --name "Widget" \
  --description "A tool that makes widgets." \
  --decision "Use Python — the team knows it well." \
  --question "Which widget formats matter first?" \
  --living-doc "docs/design.md=Architecture overview" \
  --user-story $'The user runs `widget make`.\nA widget appears.'
```

`--dry-run` prints the rendered `BuildLog.md` without writing anything.
`--force` overwrites existing files. Run `buildlog init --help` for all options.

In a directory that already holds a project (any visible top-level entry), the
defaults change: the baseline lists the top-level contents, an existing
`README.md` is listed as a living doc, and the first next step is to review the
existing project. The initial concept is wrapped to 80 columns; code blocks,
headings, quotes, and tables are left unchanged.

## Development

```sh
uv sync
uv run pytest
uv run buildlog init --dry-run -n Demo --description "Demo."
```

Templates live in `src/buildlog/templates/`: `BuildLogGuidelines.md` is copied
verbatim, and `BuildLog.md.j2` is a Jinja2 template rendered by
`src/buildlog/render.py`. Agents working on this repository: see
[AGENTS.md](AGENTS.md).
