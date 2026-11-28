# Installing BuildLog (for coding agents)

Follow this procedure when a human asks you to install BuildLog into a project,
for example: "Please install https://github.com/zparmley/BuildLog".

The goal is to add two files to the root of the human's project:

- `BuildLogGuidelines.md`: an exact copy of the BuildLog guidelines.
- `BuildLog.md`: a build log with a `## Current State` block and an initial
  entry that describes the project as it is now.

Infer everything you can from the project and your own context. Ask the human
only for what you cannot infer, and ask once.

## Rules

- **Target**: Install into the human's project (normally the root of the
  current git repository), not into a clone of the BuildLog repository. If the
  target is unclear, ask.
- **Never overwrite**: If `BuildLog.md` already exists in the target, stop and
  tell the human. If only `BuildLogGuidelines.md` exists, ask before replacing
  it.
- **Copy the guidelines exactly**: Download `BuildLogGuidelines.md` byte for
  byte. Do not retype, summarize, or edit it. Web-reading tools that summarize
  or convert pages are not acceptable for this file; use `uvx` (step 4) or a
  raw download such as `curl`.
- **Do not commit**: Leave the new files uncommitted unless the human asks.
- **Write to the guidelines' standard**: Text you put in `BuildLog.md` follows
  the `Language` and `Section Guidelines` sections of the guidelines.

## Sources

- Guidelines (raw):
  `https://raw.githubusercontent.com/zparmley/BuildLog/main/src/buildlog/templates/BuildLogGuidelines.md`
- `BuildLog.md` template (Jinja2, for the manual fallback):
  `https://raw.githubusercontent.com/zparmley/BuildLog/main/src/buildlog/templates/BuildLog.md.j2`
- CLI: `uvx --from git+https://github.com/zparmley/BuildLog buildlog init --help`

These sources track the `main` branch.

## Step 1: Read the guidelines

Download the guidelines and read them in full, especially `File Structure and
Mutability`, `Initial Entry`, `Entry Format`, and `Language`. Everything you
write must conform to them.

## Step 2: Infer what you can

Inspect the target project. Do not ask the human for anything on this list
unless you cannot determine it.

| Value | Where to look | `buildlog init` flag |
|---|---|---|
| Project name | README title; `pyproject.toml`, `package.json`, `Cargo.toml`, `go.mod`; directory name | `--name` |
| One-sentence description | README introduction; package metadata description | `--description` |
| Author | The human's handle (owner in `git remote -v`, or `git config user.name`), then your own `{agent}/{model}` ID, human first | `--author` |
| Date | Today's local date, `YYYY-MM-DD` | `--date` |
| Baseline | What exists (code, tests, build) and whether it works. Run the test suite only if the command is obvious, fast, and has no side effects; otherwise say the status is not recorded. | `--baseline` |
| Living docs | `README.md`, `docs/`, ADRs, design docs, `CONTRIBUTING.md` | `--living-doc PATH=description` (repeatable) |
| Areas | Short tags for the main parts of the project | `--areas` (comma-separated) |
| Initial concept | What the project is for, from the README or docs, in your own words | `--concept` or `--concept-file` |
| Decisions already made | Facts the codebase establishes (language, framework, package manager, license), each with a rationale such as "Established by the existing codebase." | `--decision` (repeatable) |

In an empty directory, most of these values will be unknown. That is expected.

## Step 3: Ask the human, once

Send one message that:

1. Shows what you inferred, compactly, and asks the human to correct anything
   wrong.
2. Asks only for what you could not infer. Typical questions:
   - What is the project for? (only if the README or docs do not say)
   - Which decisions are already made, and why?
   - What open questions exist?
   - What is the goal of the first work session?
   - Optionally, a user story: the steps a user takes to get value from the
     project.
3. Proposes an answer for each question where you have a reasonable guess, so
   the human can confirm instead of write.

Accept "skip" for any optional value. Do not ask a second round unless an
answer is contradictory or a required value (name, description) is still
missing.

## Step 4: Write the files

### Preferred: the `buildlog init` CLI

If `uv --version` succeeds, run the CLI non-interactively. Pass each list item
as a separate repeated flag. Pass multi-line values with `--concept-file` (write
the concept to a temporary file first) or a shell multi-line string.
`--user-story` takes one step per line.

```sh
uvx --from git+https://github.com/zparmley/BuildLog buildlog init --no-input \
  --dir "<project root>" \
  --name "<name>" \
  --description "<one sentence>" \
  --author "<human handle>, <agent>/<model>" \
  --baseline "<what exists and its verification status>" \
  --living-doc "README.md=<description>" \
  --decision "<decision> — <rationale>" \
  --question "<open question>" \
  --next-step "<goal of the first work session>" \
  --concept-file "<temporary file>" \
  --dry-run
```

1. Run the command with `--dry-run` and review the output against the
   guidelines.
2. Run it again without `--dry-run` to write both files.
3. Omit flags for values you do not have. `buildlog init` omits empty sections,
   numbers decisions (`D-001`) and questions (`Q-001`), and wraps text to 80
   columns.

### Fallback: write the files manually

If `uv` is not available:

1. Download `BuildLogGuidelines.md` from the raw URL in `Sources` with `curl`
   (or an equivalent raw download) and save it unchanged at the project root.
2. Write `BuildLog.md` by hand. Follow the structure of the `BuildLog.md.j2`
   template and the `Initial Entry` section of the guidelines: an `#` title, the
   preamble, `## Current State` (`Baseline`, `Living Docs`,
   `Active Open Questions`, `Next Steps`), then the initial entry
   `## {YYYY-MM-DD}.0 Initial session`. Omit empty sections. Wrap prose at 80
   columns.

## Step 5: Point future sessions at the build log

Future agents must read the build log at the start of every session. Add this
section to the instruction file that agents read in this project:

```markdown
## Build log

At the start of every session, read `BuildLogGuidelines.md` in full, then
`BuildLog.md`, and follow the `Agent Workflow` section of the guidelines.
```

- Use the instruction file your own tool reads (for example, `CLAUDE.md` for
  Claude Code, `AGENTS.md` for tools that follow that convention). If the
  project already has one of these files, ask the human before you edit it.
- If no instruction file exists, create one with only this section, and tell
  the human.

## Step 6: Report

Tell the human:

- The files you wrote or changed.
- Which values you inferred and which the human gave.
- Anything you guessed or could not verify (for example, a test status that you
  did not run).
- That the new files are not committed.

Then, if the human wants to start work, follow `Agent Workflow` >
`Session Start` in `BuildLogGuidelines.md`.
