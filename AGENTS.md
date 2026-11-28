# Agent Instructions

## Installing BuildLog into another project

If a human asked you to install BuildLog (for example, "Please install
https://github.com/zparmley/BuildLog"), follow [INSTALL.md](INSTALL.md). Do not
modify this repository.

## Working on BuildLog itself

### Build log

At the start of every session, read `BuildLogGuidelines.md` in full, then
`BuildLog.md`, and follow the `Agent Workflow` section of the guidelines.

### Layout

- `src/buildlog/cli.py`: The `buildlog` Typer app and the `init` command.
- `src/buildlog/render.py`: Renders and writes the initial build log files.
- `src/buildlog/templates/BuildLogGuidelines.md`: Source of truth for the
  guidelines that `buildlog init` writes.
- `src/buildlog/templates/BuildLog.md.j2`: Jinja2 template for a new
  `BuildLog.md`.
- `BuildLogGuidelines.md`, `BuildLog.md` (repository root): This project's own
  build log. The root guidelines are a copy of the bundled template.
- `INSTALL.md`: Procedure for agents that install BuildLog into a project.

### Rules

- Run `uv run pytest` before you report work as done.
- When you change the rules in the bundled `BuildLogGuidelines.md`, increase
  its `Guidelines version` line, and ask the human whether to copy the new
  version to the root `BuildLogGuidelines.md`.
- When you change `buildlog init` flags or output, update `INSTALL.md` and
  `README.md` to match.
- Do not add agent attribution (for example, `Co-Authored-By` trailers) to
  commit messages or pull request descriptions.

### Commands

```sh
uv sync                     # install dependencies
uv run pytest               # run tests
uv run buildlog init --dry-run -n Demo --description "Demo."
```
