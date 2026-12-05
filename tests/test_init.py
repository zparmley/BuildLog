import re
from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner

from buildlog.cli import app
from buildlog.render import (
    DEFAULT_BASELINE,
    DEFAULT_NEXT_STEP,
    EXISTING_NEXT_STEP,
    InitAnswers,
    guidelines_text,
    render_buildlog,
    scan_directory,
    wrap_markdown,
    write_project,
)

runner = CliRunner()

FULL = InitAnswers(
    project_name="Widget",
    description="A tool that makes widgets",
    author="jdoe",
    date=date(2026, 11, 28),
    concept="Widget makes widgets.\n\n- Fast\n- Small",
    decisions=["Use Python — the team knows it."],
    open_questions=["Which widget formats matter first?", "Is a GUI needed?"],
    next_steps=["Scaffold the package."],
    user_stories=[["The user runs `widget make`.", "A widget appears."]],
)


def h2_h3(text: str) -> list[str]:
    return re.findall(r"^#{2,4} .+$", text, flags=re.M)


def assert_well_formed(text: str) -> None:
    assert "\n\n\n" not in text
    assert text.endswith("\n") and not text.endswith("\n\n")
    assert "{" not in text and "}" not in text
    for line in text.splitlines():
        assert line == line.rstrip()
    # No heading is immediately followed by another heading (no empty sections).
    lines = [line for line in text.splitlines() if line]
    for a, b in zip(lines, lines[1:]):
        if a.startswith("#") and b.startswith("#"):
            level = lambda h: len(h) - len(h.lstrip("#"))
            assert level(b) > level(a), f"empty section: {a}"


def test_full_render_has_all_sections():
    text = render_buildlog(FULL)
    assert_well_formed(text)
    assert h2_h3(text) == [
        "## Current State",
        "### Baseline",
        "### Living Docs",
        "### Active Open Questions",
        "### Next Steps",
        "## 2026-11-28.0 Initial session",
        "### Summary",
        "### Outcomes",
        "### Decisions",
        "### Open Questions",
        "### Next Steps",
        "### Changelog",
        "### Additional Details",
        "#### Initial Concept",
        "#### User Story 1",
    ]
    assert text.startswith("# Widget Build Log\n")
    assert "- **D-001**: Use Python — the team knows it." in text
    assert text.count("- **Q-002**: Is a GUI needed?") == 2
    assert "A tool that makes widgets." in text
    assert "1. The user runs `widget make`.\n2. A widget appears." in text
    assert "Author: jdoe\nAreas: project-setup, docs" in text


def test_minimal_render_omits_empty_sections():
    text = render_buildlog(InitAnswers("Widget", "Makes widgets.", "jdoe"))
    assert_well_formed(text)
    headings = h2_h3(text)
    for absent in ("### Decisions", "### Open Questions", "### Additional Details"):
        assert absent not in headings
    assert "### Active Open Questions\n\nNone open.\n" in text
    assert DEFAULT_BASELINE.split(".")[0] in text
    assert DEFAULT_NEXT_STEP.split()[0] in text
    assert "Documented the initial" not in text


def test_long_items_wrap_at_80_with_hanging_indent():
    long = "word " * 40
    text = render_buildlog(
        InitAnswers("W", "d", "a", open_questions=[long], decisions=[long])
    )
    assert max(len(line) for line in text.splitlines()) <= 80
    assert "\n  word" in text


def test_write_project_refuses_to_overwrite(tmp_path: Path):
    write_project(FULL, tmp_path)
    assert (tmp_path / "BuildLogGuidelines.md").read_text() == guidelines_text()
    with pytest.raises(FileExistsError):
        write_project(FULL, tmp_path)
    write_project(FULL, tmp_path, force=True)


def test_cli_non_interactive(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "init", "--dir", str(tmp_path), "--name", "Widget",
            "--description", "Makes widgets", "--author", "agent/model",
            "--date", "2026-11-28", "--question", "Q one?", "--question", "Q two?",
            "--decision", "Use Python — reasons.",
            "--user-story", "1. Step one\n2. Step two",
        ],
    )
    assert result.exit_code == 0, result.output
    text = (tmp_path / "BuildLog.md").read_text()
    assert_well_formed(text)
    assert "## 2026-11-28.0 Initial session" in text
    assert "1. Step one\n2. Step two" in text
    assert "**Q-002**: Q two?" in text


def test_cli_requires_name_and_description(tmp_path: Path):
    result = runner.invoke(app, ["init", "--dir", str(tmp_path), "--name", "W"])
    assert result.exit_code == 2
    assert "--description" in result.output
    assert not (tmp_path / "BuildLog.md").exists()


def test_cli_existing_files_need_force(tmp_path: Path):
    args = ["init", "--dir", str(tmp_path), "--name", "W", "--description", "D"]
    assert runner.invoke(app, args).exit_code == 0
    assert runner.invoke(app, args).exit_code == 1
    assert runner.invoke(app, [*args, "--force"]).exit_code == 0


def test_cli_dry_run_writes_nothing(tmp_path: Path):
    result = runner.invoke(
        app, ["init", "--dir", str(tmp_path), "-n", "W", "--description", "D", "--dry-run"]
    )
    assert result.exit_code == 0
    assert result.stdout.startswith("# W Build Log")
    assert list(tmp_path.iterdir()) == []


def test_cli_bad_date(tmp_path: Path):
    result = runner.invoke(
        app, ["init", "--dir", str(tmp_path), "-n", "W", "--description", "D", "--date", "11/28"]
    )
    assert result.exit_code != 0


def test_wrap_markdown_wraps_paragraphs_and_lists():
    text = (
        "A set of guidelines.  " + "word " * 30 + "\n"
        "joined line.\n\n"
        "- " + "item " * 25 + "\n"
        "  continued\n"
        "  - nested " + "deep " * 20 + "\n"
        "1. numbered " + "step " * 20
    )
    out = wrap_markdown(text)
    assert max(len(line) for line in out.splitlines()) <= 80
    assert "guidelines. word" in out  # double space collapsed
    assert "joined line." in out
    lines = out.splitlines()
    assert lines[lines.index("") + 1].startswith("- item")
    assert any(line.startswith("  item") or line.startswith("  continued") for line in lines)
    assert any(line.startswith("  - nested") for line in lines)
    assert any(line.startswith("    deep") for line in lines)
    assert any(line.startswith("   step") for line in lines)


def test_wrap_markdown_leaves_code_headings_and_tables():
    long = "x " * 60
    text = (
        f"##### Heading {long}\n\n"
        f"```\n{long}\n\n{long}\n```\n"
        f"| a | {long} |\n|---|---|\n\n"
        f"> quote {long}\n\n"
        f"    indented code {long}"
    )
    out = wrap_markdown(text)
    for line in text.splitlines():
        assert line.rstrip() in out.splitlines()


def test_scan_directory_ignores_hidden_and_outputs(tmp_path: Path):
    for name in (".git", "src"):
        (tmp_path / name).mkdir()
    for name in (".python-version", "README.md", "BuildLog.md", "BuildLogGuidelines.md"):
        (tmp_path / name).write_text("")
    assert scan_directory(tmp_path) == ["README.md", "src/"]
    assert scan_directory(tmp_path / "missing") == []


def test_existing_project_defaults():
    text = render_buildlog(
        InitAnswers("W", "Makes widgets.", "jdoe", existing_entries=["README.md", "src/"])
    )
    assert_well_formed(text)
    assert "An existing project. Top-level contents: `README.md`, `src/`." in text
    assert "Added a build log (`BuildLogGuidelines.md` and `BuildLog.md`) to the" in text
    assert "- [README.md](README.md) — Existing project README." in text
    assert EXISTING_NEXT_STEP.split(",")[0] in " ".join(text.split())
    assert "None yet." not in text


def test_existing_project_baseline_truncates_long_listings():
    entries = [f"f{i}.txt" for i in range(20)]
    text = render_buildlog(InitAnswers("W", "D", "a", existing_entries=entries))
    assert "and 8 more" in text


def test_cli_in_existing_project(tmp_path: Path):
    (tmp_path / "pyproject.toml").write_text("")
    result = runner.invoke(
        app, ["init", "--dir", str(tmp_path), "-n", "W", "--description", "D"]
    )
    assert result.exit_code == 0, result.output
    assert "Warning" not in result.output
    text = (tmp_path / "BuildLog.md").read_text()
    assert "Top-level contents: `pyproject.toml`." in text


def test_cli_concept_is_wrapped(tmp_path: Path):
    result = runner.invoke(
        app,
        ["init", "--dir", str(tmp_path), "-n", "W", "--description", "D",
         "--concept", "Long  concept. " + "word " * 40],
    )
    assert result.exit_code == 0, result.output
    text = (tmp_path / "BuildLog.md").read_text()
    assert_well_formed(text)
    assert "Long concept. word" in text


def test_guidelines_carry_a_version_line():
    assert re.search(r"^Guidelines version: \d+$", guidelines_text(), flags=re.M)


def test_guidelines_define_compaction():
    text = guidelines_text()
    assert "## Compaction" in text
    assert "`docs/BuildLogArchive.md`" in text
    assert "more than 40 entries" in text
    assert "docs/archive/" not in text


def test_living_docs_render_with_readme_first():
    text = render_buildlog(
        InitAnswers(
            "W", "D", "a",
            existing_entries=["README.md", "docs/"],
            living_docs=["docs/design.md=Architecture overview", "docs/my notes.md"],
        )
    )
    assert_well_formed(text)
    assert (
        "### Living Docs\n\n"
        "- [README.md](README.md) — Existing project README.\n"
        "- [docs/design.md](docs/design.md) — Architecture overview.\n"
        "- [docs/my notes.md](<docs/my notes.md>)\n"
    ) in text


def test_given_readme_living_doc_is_not_duplicated():
    text = render_buildlog(
        InitAnswers("W", "D", "a", existing_entries=["README.md"],
                    living_docs=["README.md=Setup and usage"])
    )
    assert text.count("[README.md]") == 1
    assert "Setup and usage." in text


def test_cli_living_doc_flag_and_missing_warning(tmp_path: Path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "spec.md").write_text("")
    result = runner.invoke(
        app,
        ["init", "--dir", str(tmp_path), "-n", "W", "--description", "D",
         "--living-doc", "docs/spec.md=The spec", "--living-doc", "docs/missing.md"],
    )
    assert result.exit_code == 0, result.output
    assert "living doc not found: docs/missing.md" in result.output
    assert "not found: docs/spec.md" not in result.output
    text = (tmp_path / "BuildLog.md").read_text()
    assert "- [docs/spec.md](docs/spec.md) — The spec." in text


def test_cli_living_doc_without_path_is_rejected(tmp_path: Path):
    result = runner.invoke(
        app, ["init", "--dir", str(tmp_path), "-n", "W", "--description", "D",
              "--living-doc", "=no path"],
    )
    assert result.exit_code == 2
    assert not (tmp_path / "BuildLog.md").exists()
