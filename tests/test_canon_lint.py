import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from canon_lint import legacy_status_names, shared_skills, stamp_issues


def test_exempt_stamp_must_not_require_the_board():
    text = (
        "Без GitHub Projects\n"
        "## Agent canon\nшесть колонок доски\n"
    )
    assert stamp_issues(text) == [
        "exempt repo stamp still requires the six board columns"
    ]


def test_tracked_repo_needs_the_roster():
    assert "missing roster stamp" in stamp_issues("# repo\n")


def test_roster_stamp_is_enough():
    text = "see agents/ROSTER.md\n"
    assert stamp_issues(text) == []
    windows = "see agents\\ROSTER.md\n"
    assert stamp_issues(windows) == []


def test_stale_drive_is_an_error():
    text = "agents/ROSTER.md and D:\\Git\\github-projects-workflow\n"
    assert "stale D:\\Git path" in stamp_issues(text)


def test_legacy_status_names_are_flagged():
    text = "| Backlog | id |\nStatus column Review here\n"
    assert legacy_status_names(text) == ["Backlog", "Review"]


def test_canonical_status_names_are_not_flagged():
    text = "| Todo | id |\n| In review | id |\n## Skeptic Review r1\n"
    assert legacy_status_names(text) == []


def test_shared_skills_lists_canon_dirs(tmp_path):
    (tmp_path / "alpha").mkdir()
    (tmp_path / "beta").mkdir()
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    assert shared_skills(str(tmp_path)) == ["alpha", "beta"]
    assert shared_skills(str(tmp_path / "missing")) == []
