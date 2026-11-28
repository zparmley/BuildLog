"""`buildlog` command-line interface."""

from __future__ import annotations

import getpass
import re
import sys
from datetime import date
from pathlib import Path
from typing import Annotated, Optional

import questionary
import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.rule import Rule

from buildlog import __version__
from buildlog.render import (
    DEFAULT_AREAS,
    OUTPUT_FILENAMES,
    InitAnswers,
    default_baseline,
    default_next_step,
    existing_outputs,
    render_buildlog,
    resolve_living_docs,
    scan_directory,
    write_project,
)

app = typer.Typer(
    help="Initialize and maintain agent-oriented build logs.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode="rich",
)

err = Console(stderr=True)
out = Console()

_STEP_NUMBER = re.compile(r"^\s*(?:\d+[.)]|[-*])\s+")


def _version(value: bool) -> None:
    if value:
        print(__version__)
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version", callback=_version, is_eager=True, help="Show the version."
        ),
    ] = False,
) -> None:
    """Initialize and maintain agent-oriented build logs."""


def _parse_story(text: str) -> list[str]:
    """Split a `--user-story` value into steps: one step per line."""
    return [
        _STEP_NUMBER.sub("", line).strip() for line in text.splitlines() if line.strip()
    ]


def _ask(question: questionary.Question):
    try:
        return question.unsafe_ask()
    except KeyboardInterrupt:
        err.print("[yellow]Aborted.[/yellow]")
        raise typer.Exit(130) from None


def _required(text: str) -> bool | str:
    return bool(text.strip()) or "Required."


def _ask_list(prompt: str, hint: str) -> list[str]:
    """Ask for items one at a time until a blank answer."""
    out.print(f"[dim]{hint} Leave blank to finish.[/dim]")
    items: list[str] = []
    while True:
        answer = _ask(questionary.text(f"{prompt} {len(items) + 1}:"))
        if not answer.strip():
            return items
        items.append(answer.strip())


def _interactive(answers: InitAnswers, given: set[str], directory: Path) -> None:
    """Prompt for every field not given on the command line."""
    out.print(Rule("[bold]buildlog init[/bold]"))
    out.print(f"Writing to [cyan]{directory}[/cyan]\n")

    if "name" not in given:
        answers.project_name = _ask(
            questionary.text("Project name:", validate=_required)
        ).strip()
    if "description" not in given:
        answers.description = _ask(
            questionary.text(
                "One-sentence description:",
                instruction="(what the project is and what it aims to do)",
                validate=_required,
            )
        ).strip()
    if "author" not in given:
        answers.author = _ask(
            questionary.text(
                "Author(s), comma-separated:",
                default=answers.author,
                validate=_required,
            )
        ).strip()
    if "baseline" not in given:
        if answers.existing_entries:
            out.print(
                "[yellow]This directory already contains a project.[/yellow] "
                "Describe what exists and whether it works (tests, build)."
            )
        answers.baseline = _ask(
            questionary.text(
                "Baseline:",
                default=default_baseline(answers.existing_entries),
                validate=_required,
            )
        ).strip()
    if "concept" not in given:
        answers.concept = _ask(
            questionary.text(
                "Initial concept (optional):",
                multiline=True,
                instruction="(Markdown; Esc then Enter to finish)",
            )
        ).strip()
    if "decisions" not in given:
        answers.decisions = _ask_list(
            "Decision",
            "Decisions already made, each with its rationale "
            "(for example: Use Python — the team knows it well).",
        )
    if "living_docs" not in given:
        readme_note = (
            " README.md is listed automatically."
            if "README.md" in answers.existing_entries
            else ""
        )
        answers.living_docs = _ask_list(
            "Living doc",
            "Existing docs to list in Current State, as PATH=description "
            "(for example: docs/design.md=Architecture overview)." + readme_note,
        )
    if "questions" not in given:
        answers.open_questions = _ask_list("Open question", "Known unknowns.")
    if "next_steps" not in given:
        answers.next_steps = _ask_list(
            "Next step",
            "Goals for the first work session. "
            f"Default: {default_next_step(answers.existing_entries)}",
        )
    if "user_stories" not in given:
        while _ask(
            questionary.confirm(
                f"Add user story {len(answers.user_stories) + 1}?", default=False
            )
        ):
            steps = _ask_list("Step", "One user-visible step per answer.")
            if steps:
                answers.user_stories.append(steps)


@app.command()
def init(
    directory: Annotated[
        Path,
        typer.Option(
            "--dir", "-d", help="Directory to write into.", file_okay=False
        ),
    ] = Path("."),
    name: Annotated[
        Optional[str], typer.Option("--name", "-n", help="Project name.")
    ] = None,
    description: Annotated[
        Optional[str],
        typer.Option("--description", help="One-sentence project description."),
    ] = None,
    author: Annotated[
        Optional[str],
        typer.Option(
            help="Author(s) of the initial entry, comma-separated, human first. "
            "[default: $USER]"
        ),
    ] = None,
    entry_date: Annotated[
        Optional[str],
        typer.Option("--date", help="Entry date, YYYY-MM-DD. [default: today]"),
    ] = None,
    baseline: Annotated[
        Optional[str],
        typer.Option(help="What exists now and its verification status."),
    ] = None,
    areas: Annotated[
        Optional[str],
        typer.Option(help=f"Comma-separated area tags. [default: {', '.join(DEFAULT_AREAS)}]"),
    ] = None,
    concept: Annotated[
        Optional[str], typer.Option(help="Initial concept (Markdown).")
    ] = None,
    concept_file: Annotated[
        Optional[Path],
        typer.Option(
            help="Read the initial concept from a Markdown file.",
            exists=True,
            dir_okay=False,
        ),
    ] = None,
    decision: Annotated[
        Optional[list[str]],
        typer.Option(help="A decision already made, with rationale. Repeatable."),
    ] = None,
    question: Annotated[
        Optional[list[str]], typer.Option(help="An open question. Repeatable.")
    ] = None,
    next_step: Annotated[
        Optional[list[str]],
        typer.Option(help="A goal for the first work session. Repeatable."),
    ] = None,
    living_doc: Annotated[
        Optional[list[str]],
        typer.Option(
            help="A living doc as PATH=description (or PATH). Repeatable. "
            "An existing README.md is listed automatically."
        ),
    ] = None,
    user_story: Annotated[
        Optional[list[str]],
        typer.Option(help="A user story, one step per line. Repeatable."),
    ] = None,
    no_input: Annotated[
        bool,
        typer.Option(
            "--no-input",
            help="Never prompt; fail if required values are missing. "
            "Implied when stdin is not a terminal.",
        ),
    ] = False,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Overwrite existing files.")
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Print BuildLog.md to stdout; write nothing."),
    ] = False,
) -> None:
    """Write [bold]BuildLogGuidelines.md[/bold] and [bold]BuildLog.md[/bold] for a new project.

    Prompts for anything not passed as a flag. Pass [bold]--no-input[/bold] (or run
    without a terminal) to use flags only, for example from an agent.
    """
    if concept is not None and concept_file is not None:
        raise typer.BadParameter("pass --concept or --concept-file, not both")
    if concept_file is not None:
        concept = concept_file.read_text(encoding="utf-8")

    try:
        parsed_date = date.fromisoformat(entry_date) if entry_date else date.today()
    except ValueError:
        raise typer.BadParameter(f"not a YYYY-MM-DD date: {entry_date}") from None

    given = {
        key
        for key, value in {
            "name": name,
            "description": description,
            "author": author,
            "baseline": baseline,
            "concept": concept,
            "decisions": decision,
            "questions": question,
            "next_steps": next_step,
            "user_stories": user_story,
            "living_docs": living_doc,
        }.items()
        if value is not None
    }
    answers = InitAnswers(
        project_name=name or "",
        description=description or "",
        author=author or getpass.getuser(),
        date=parsed_date,
        baseline=baseline or "",
        areas=[a.strip() for a in areas.split(",")] if areas else list(DEFAULT_AREAS),
        concept=concept or "",
        decisions=decision or [],
        open_questions=question or [],
        next_steps=next_step or [],
        user_stories=[_parse_story(s) for s in user_story or []],
        living_docs=living_doc or [],
    )

    directory = directory.resolve()
    answers.existing_entries = scan_directory(directory)
    interactive = not no_input and sys.stdin.isatty() and sys.stdout.isatty()

    if interactive:
        _interactive(answers, given, directory)
    else:
        missing = [
            flag
            for flag, value in (("--name", name), ("--description", description))
            if not (value and value.strip())
        ]
        if missing:
            err.print(f"[red]Missing required option(s):[/red] {', '.join(missing)}")
            raise typer.Exit(2)

    try:
        text = render_buildlog(answers)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from None
    for doc in resolve_living_docs(answers):
        if not (directory / doc.path).exists():
            err.print(f"[yellow]Warning:[/yellow] living doc not found: {doc.path}")

    if dry_run:
        sys.stdout.write(text)
        return

    clashes = existing_outputs(directory)
    if clashes and not force:
        names = ", ".join(p.name for p in clashes)
        if not interactive:
            err.print(f"[red]Already exists:[/red] {names}. Pass --force to overwrite.")
            raise typer.Exit(1)
        if not _ask(questionary.confirm(f"Overwrite {names}?", default=False)):
            raise typer.Exit(1)

    if interactive:
        out.print(Rule("Preview: BuildLog.md"))
        out.print(Markdown(text))
        out.print(Rule())
        if not _ask(
            questionary.confirm(f"Write {' and '.join(OUTPUT_FILENAMES)}?", default=True)
        ):
            raise typer.Exit(1)

    for path in write_project(answers, directory, force=True):
        err.print(f"[green]Wrote[/green] {path}")
