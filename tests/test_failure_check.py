import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from failure_check import hits, is_git_worktree, parse_entries


SAMPLE = """
### F-001 gate escape
- kind: code
- area: `contracts/**`, `engine/services/gate_*.py`
- symptom: bad input passed
- root_cause: shape only
- fix: closed set
- prevention: probe valid shape with wrong semantics
- prevention_state: landed(tests/test_gate.py)
- issues: #13
- instances: 2 (last seen 2026-09-13)

### W-001 quoting
- kind: process
- area: `-`
- symptom: nested shell ate quotes
- root_cause: two parsers
- fix: use a file
- prevention: retry via a file
- prevention_state: proposed
- issues: station
- instances: 1 (last seen 2026-12-18)
"""


def test_parse_and_match(tmp_path):
    path = tmp_path / "INDEX.md"
    path.write_text(SAMPLE, encoding="utf-8")
    entries = parse_entries(str(path))
    assert [e["id"] for e in entries] == ["F-001", "W-001"]
    matched = hits(entries, ["contracts/foo.py"])
    assert [e["id"] for e in matched] == ["F-001"]
    assert hits(entries, ["docs/readme.md"]) == []


def test_missing_index_exits(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from failure_check import main
    try:
        main(["failure_check.py", "--all"])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("expected exit 2")


def test_diff_outside_git_exits_with_hint(tmp_path, monkeypatch):
    journal = tmp_path / "docs" / "failures"
    journal.mkdir(parents=True)
    (journal / "INDEX.md").write_text(SAMPLE, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    from failure_check import main
    try:
        main(["failure_check.py", "--diff"])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("expected exit 2")


def test_is_git_worktree(tmp_path):
    repo = Path(__file__).resolve().parent.parent
    assert is_git_worktree(str(repo)) is True
    assert is_git_worktree(str(tmp_path)) is False
