"""Render and write the initial build log files."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass, field
from datetime import date
from importlib.resources import files
from pathlib import Path

import jinja2

GUIDELINES_FILENAME = "BuildLogGuidelines.md"
BUILDLOG_FILENAME = "BuildLog.md"
OUTPUT_FILENAMES = (GUIDELINES_FILENAME, BUILDLOG_FILENAME)

DEFAULT_BASELINE = (
    "A directory containing only `BuildLogGuidelines.md` and `BuildLog.md`. "
    "No application code or tests exist yet."
)
EXISTING_BASELINE = (
    "An existing project. Top-level contents: {entries}. The verification "
    "status is not yet recorded."
)
DEFAULT_AREAS = ("project-setup", "docs")
DEFAULT_NEXT_STEP = (
    "Review the initial concept with the agent and agree on the goal of the "
    "first work session."
)
EXISTING_NEXT_STEP = (
    "Review the existing project with the agent, record its verification "
    "status, and agree on the goal of the first work session."
)
MAX_LISTED_ENTRIES = 12

WIDTH = 80

_TEMPLATES = files("buildlog") / "templates"


@dataclass
class InitAnswers:
    """Everything needed to render the initial `BuildLog.md`."""

    project_name: str
    description: str
    author: str
    date: date = field(default_factory=date.today)
    baseline: str = ""
    """Empty means the default for `existing_entries`."""
    areas: list[str] = field(default_factory=lambda: list(DEFAULT_AREAS))
    concept: str = ""
    decisions: list[str] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)
    user_stories: list[list[str]] = field(default_factory=list)
    existing_entries: list[str] = field(default_factory=list)
    """Top-level entries already in the target directory (see `scan_directory`)."""
    living_docs: list[str] = field(default_factory=list)
    """Living docs as `PATH=description` or `PATH` (see `parse_living_doc`)."""


def scan_directory(directory: Path) -> list[str]:
    """List the visible top-level entries of an existing project directory.

    Hidden entries and the `buildlog init` output files are ignored, so a
    directory holding only dotfiles (for example `.git`) counts as empty.
    Directory names end with `/`.
    """
    if not directory.is_dir():
        return []
    return sorted(
        p.name + ("/" if p.is_dir() else "")
        for p in directory.iterdir()
        if not p.name.startswith(".") and p.name not in OUTPUT_FILENAMES
    )


def default_baseline(existing_entries: list[str]) -> str:
    if not existing_entries:
        return DEFAULT_BASELINE
    shown = [f"`{e}`" for e in existing_entries[:MAX_LISTED_ENTRIES]]
    extra = len(existing_entries) - MAX_LISTED_ENTRIES
    if extra > 0:
        shown.append(f"and {extra} more")
    return EXISTING_BASELINE.format(entries=", ".join(shown))


def default_next_step(existing_entries: list[str]) -> str:
    return EXISTING_NEXT_STEP if existing_entries else DEFAULT_NEXT_STEP


@dataclass(frozen=True)
class LivingDoc:
    path: str
    description: str = ""

    @property
    def target(self) -> str:
        """Markdown link target; angle brackets allow spaces in the path."""
        return f"<{self.path}>" if " " in self.path else self.path


README_LIVING_DOC = LivingDoc("README.md", "Existing project README.")


def parse_living_doc(value: str) -> LivingDoc:
    """Parse `PATH=description` or `PATH` into a `LivingDoc`."""
    path, _, description = value.partition("=")
    path = path.strip()
    if not path:
        raise ValueError(f"living doc has no path: {value!r}")
    return LivingDoc(path, _sentence(description) if description.strip() else "")


def resolve_living_docs(answers: InitAnswers) -> list[LivingDoc]:
    """Return the given living docs, plus an existing `README.md` if not given."""
    docs = [parse_living_doc(v) for v in answers.living_docs if v.strip()]
    if "README.md" in answers.existing_entries and all(
        d.path.removeprefix("./") != "README.md" for d in docs
    ):
        docs.insert(0, README_LIVING_DOC)
    return docs


@dataclass(frozen=True)
class _Numbered:
    id: str
    text: str


def _normalize(text: str) -> str:
    return " ".join(text.split())


def _sentence(text: str) -> str:
    text = _normalize(text)
    if text and text[-1] not in ".!?":
        text += "."
    return text


def _para(text: str) -> str:
    """Wrap a single paragraph to `WIDTH` columns."""
    return textwrap.fill(
        _normalize(text), WIDTH, break_long_words=False, break_on_hyphens=False
    )


def _item(text: str, indent: int) -> str:
    """Wrap a list item, marker included; continuation lines get `indent`."""
    return textwrap.fill(
        _normalize(text),
        WIDTH,
        subsequent_indent=" " * indent,
        break_long_words=False,
        break_on_hyphens=False,
    )


_FENCE = re.compile(r"^\s*(```|~~~)")
_LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
_VERBATIM = re.compile(r"^\s*(#|>|\||    |\t)|^\s*([-*_])(\s*\2){2,}\s*$")


def _wrap_block(lines: list[str]) -> list[str]:
    """Wrap one blank-line-separated Markdown block of paragraphs and lists."""
    if any(_VERBATIM.match(line) for line in lines if not _LIST_ITEM.match(line)):
        return lines
    groups: list[tuple[str, str, list[str]]] = []  # (indent, marker, words)
    for line in lines:
        if m := _LIST_ITEM.match(line):
            groups.append((m.group(1), m.group(2) + " ", [m.group(3)]))
        elif groups:
            groups[-1][2].append(line)
        else:
            groups.append(("", "", [line]))
    out: list[str] = []
    for indent, marker, parts in groups:
        out.extend(
            textwrap.wrap(
                _normalize(" ".join(parts)),
                WIDTH,
                initial_indent=indent + marker,
                subsequent_indent=indent + " " * len(marker),
                break_long_words=False,
                break_on_hyphens=False,
            )
        )
    return out


def wrap_markdown(text: str) -> str:
    """Wrap Markdown paragraphs and list items to `WIDTH` columns.

    Fenced and indented code, headings, block quotes, tables, and horizontal
    rules are left unchanged. Runs of blank lines collapse to one.
    """
    out: list[str] = []
    block: list[str] = []
    in_fence = False

    def flush() -> None:
        if block:
            if out and out[-1] != "":
                out.append("")
            out.extend(_wrap_block(block))
            block.clear()

    for line in text.strip().splitlines():
        line = line.rstrip()
        if in_fence or _FENCE.match(line):
            if not in_fence:
                flush()
                if out and out[-1] != "":
                    out.append("")
            out.append(line)
            if _FENCE.match(line):
                in_fence = not in_fence
            continue
        if line:
            block.append(line)
        else:
            flush()
    flush()
    return "\n".join(out)


def _environment() -> jinja2.Environment:
    env = jinja2.Environment(
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=jinja2.StrictUndefined,
        autoescape=False,
    )
    env.filters["para"] = _para
    env.filters["item"] = _item
    return env


def _clean(items: list[str]) -> list[str]:
    return [_normalize(i) for i in items if i.strip()]


def render_buildlog(answers: InitAnswers) -> str:
    """Render the initial `BuildLog.md` content."""
    if not answers.project_name.strip():
        raise ValueError("project name is required")
    if not answers.description.strip():
        raise ValueError("description is required")
    if not answers.author.strip():
        raise ValueError("author is required")

    source = (_TEMPLATES / "BuildLog.md.j2").read_text(encoding="utf-8")
    template = _environment().from_string(source)

    stories = [steps for steps in (_clean(s) for s in answers.user_stories) if steps]
    text = template.render(
        project_name=_normalize(answers.project_name),
        description=_sentence(answers.description),
        author=_normalize(answers.author),
        date=answers.date.isoformat(),
        baseline=_sentence(answers.baseline)
        or default_baseline(answers.existing_entries),
        areas=_clean(answers.areas) or list(DEFAULT_AREAS),
        concept=wrap_markdown(answers.concept),
        decisions=[
            _Numbered(f"D-{n:03d}", t)
            for n, t in enumerate(_clean(answers.decisions), 1)
        ],
        open_questions=[
            _Numbered(f"Q-{n:03d}", t)
            for n, t in enumerate(_clean(answers.open_questions), 1)
        ],
        next_steps=_clean(answers.next_steps)
        or [default_next_step(answers.existing_entries)],
        user_stories=stories,
        existing=bool(answers.existing_entries),
        living_docs=resolve_living_docs(answers),
    )
    return text.rstrip() + "\n"


def guidelines_text() -> str:
    """Return the bundled `BuildLogGuidelines.md` content."""
    return (_TEMPLATES / GUIDELINES_FILENAME).read_text(encoding="utf-8")


def existing_outputs(directory: Path) -> list[Path]:
    """Return the output files that already exist in `directory`."""
    return [directory / n for n in OUTPUT_FILENAMES if (directory / n).exists()]


def write_project(
    answers: InitAnswers, directory: Path, *, force: bool = False
) -> list[Path]:
    """Write `BuildLogGuidelines.md` and `BuildLog.md` into `directory`.

    Raises `FileExistsError` if either file exists and `force` is false.
    Renders before writing, so a render error leaves `directory` untouched.
    """
    if not force and (clashes := existing_outputs(directory)):
        raise FileExistsError(", ".join(str(p) for p in clashes))
    buildlog = render_buildlog(answers)
    directory.mkdir(parents=True, exist_ok=True)
    guidelines_path = directory / GUIDELINES_FILENAME
    buildlog_path = directory / BUILDLOG_FILENAME
    guidelines_path.write_text(guidelines_text(), encoding="utf-8")
    buildlog_path.write_text(buildlog, encoding="utf-8")
    return [guidelines_path, buildlog_path]
