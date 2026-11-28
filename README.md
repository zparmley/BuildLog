# buildlog

Initialize a project with an agent-oriented build log: `BuildLogGuidelines.md`
(the rules) and `BuildLog.md` (the log, seeded with an initial entry). Point a
coding agent at both files to start a session.

## Usage

```sh
buildlog init                 # interactive: prompts for anything not passed as a flag
buildlog init --no-input \    # non-interactive (also implied when stdin is not a TTY)
  --name "Widget" \
  --description "A tool that makes widgets." \
  --decision "Use Python — the team knows it well." \
  --question "Which widget formats matter first?" \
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
`src/buildlog/render.py`.
