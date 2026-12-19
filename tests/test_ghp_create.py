"""Tests for `ghp.py create` idempotency: existence-check by exact title
among open issues + orphan-reporting on follow-up failure.

Ported from shared_trading_system #617 when its vendored ghp.py was
removed (canon is the only copy). Same pattern as test_ghp_status.py:
gh-touching seams monkeypatched (`gh`, `project_items`, `set_status`,
`cmd_link`). No network.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import ghp


def _args(**kw) -> SimpleNamespace:
    d = dict(title="T", body=None, body_file=None, status=None, epic=None)
    d.update(kw)
    return SimpleNamespace(**d)


def _resp(stdout: str, stderr: str = "") -> SimpleNamespace:
    return SimpleNamespace(returncode=0, stdout=stdout, stderr=stderr)


def _issue_list(items: list[dict]) -> SimpleNamespace:
    return _resp(json.dumps(items))


def _item(num: int) -> dict:
    return {"content": {"number": num, "type": "Issue"}}


URL7 = "https://github.com/o/r/issues/7"
URL9 = "https://github.com/o/r/issues/9"


def _patch(
    monkeypatch: pytest.MonkeyPatch,
    *,
    open_issues: list[dict],
    create_stdout: str | None = None,
    board: list[dict] | None = None,
    fail_on: tuple[str, ...] = (),
) -> tuple[list[tuple], list[tuple], list[tuple]]:
    """Wire gh/project_items/set_status/cmd_link mocks.
    Returns (gh_calls, status_calls, link_calls)."""
    gh_calls: list[tuple] = []
    st_calls: list[tuple] = []
    link_calls: list[tuple] = []

    def fake_gh(*args, check=True):
        gh_calls.append(args)
        if fail_on and args[: len(fail_on)] == fail_on:
            raise SystemExit(1)
        if args[:2] == ("issue", "list"):
            return _issue_list(open_issues)
        if args[:2] == ("issue", "create"):
            assert create_stdout is not None, "unexpected issue create"
            return _resp(create_stdout)
        if args[:2] == ("project", "item-add"):
            return _resp("")
        raise AssertionError(f"unexpected gh call {args}")

    monkeypatch.setattr(ghp, "gh", fake_gh)
    monkeypatch.setattr(
        ghp, "project_items", lambda o, n: board if board is not None else []
    )
    monkeypatch.setattr(ghp, "set_status", lambda *a, **k: st_calls.append(a))
    monkeypatch.setattr(
        ghp, "cmd_link", lambda repo, epic, task: link_calls.append((epic, task))
    )
    return gh_calls, st_calls, link_calls


# 1. Happy path: nothing exists -> create -> item-add -> set_status
def test_fresh_create_full_flow(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls, st, _ = _patch(
        monkeypatch,
        open_issues=[{"number": 5, "title": "Other", "url": "u5"}],
        create_stdout="https://github.com/o/r/issues/9\n",
        board=[],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert URL9 in capsys.readouterr().out
    assert [c[:2] for c in calls] == [
        ("issue", "list"),
        ("issue", "create"),
        ("project", "item-add"),
    ]
    assert st == [("o", "o/r", 2, "pid", 9, "Todo")]


# 2. Reuse: exact-title open issue, already on board -> no create, no add,
#    and status NOT touched without explicit --status
def test_reuse_existing_on_board(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls, st, _ = _patch(
        monkeypatch,
        open_issues=[{"number": 7, "title": "T", "url": URL7}],
        board=[_item(7)],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    out = capsys.readouterr().out
    assert "reusing" in out and URL7 in out
    assert all(c[:2] != ("issue", "create") for c in calls)
    assert all(c[:2] != ("project", "item-add") for c in calls)
    assert st == []  # no --status -> existing issue's status preserved


# 2b. Reuse WITH explicit --status -> applied to the existing issue
def test_reuse_with_explicit_status(monkeypatch: pytest.MonkeyPatch) -> None:
    _, st, _ = _patch(
        monkeypatch,
        open_issues=[{"number": 7, "title": "T", "url": URL7}],
        board=[_item(7)],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T", status="Ready"))
    assert st == [("o", "o/r", 2, "pid", 7, "Ready")]


# 3. Reuse + not on board -> item-add with the EXISTING issue's url
def test_reuse_not_on_board_adds_item(monkeypatch: pytest.MonkeyPatch) -> None:
    calls, st, _ = _patch(
        monkeypatch,
        open_issues=[{"number": 7, "title": "T", "url": URL7}],
        board=[],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    adds = [c for c in calls if c[:2] == ("project", "item-add")]
    assert len(adds) == 1 and URL7 in adds[0]
    assert st == []  # no --status -> preserved


# 4. Similar but not exact title -> creates a new issue
def test_similar_title_creates_new(monkeypatch: pytest.MonkeyPatch) -> None:
    calls, _, _ = _patch(
        monkeypatch,
        open_issues=[{"number": 5, "title": "TX", "url": "u5"}],
        create_stdout=URL9 + "\n",
        board=[],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert any(c[:2] == ("issue", "create") for c in calls)


# 5. Two open dups with same title -> reuse the lowest number
def test_reuse_picks_lowest_number(monkeypatch: pytest.MonkeyPatch) -> None:
    _, st, _ = _patch(
        monkeypatch,
        open_issues=[
            {"number": 12, "title": "T", "url": "u12"},
            {"number": 7, "title": "T", "url": URL7},
        ],
        board=[_item(7)],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T", status="Ready"))
    assert st == [("o", "o/r", 2, "pid", 7, "Ready")]


# 6. set_status dies after create -> stderr carries URL, exit propagates
def test_orphan_warning_on_set_status_failure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(
        monkeypatch,
        open_issues=[],
        create_stdout=URL9 + "\n",
        board=[],
    )

    def boom(*a, **k):
        raise SystemExit(1)

    monkeypatch.setattr(ghp, "set_status", boom)
    with pytest.raises(SystemExit) as e:
        ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert e.value.code == 1
    err = capsys.readouterr().err
    assert URL9 in err and "retry" in err


# 7. item-add dies after create -> stderr carries URL, exit propagates
def test_orphan_warning_on_item_add_failure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(
        monkeypatch,
        open_issues=[],
        create_stdout=URL9 + "\n",
        board=[],
        fail_on=("project", "item-add"),
    )
    with pytest.raises(SystemExit) as e:
        ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert e.value.code == 1
    err = capsys.readouterr().err
    assert URL9 in err and "retry" in err


# 8. --epic on reuse path -> cmd_link called with the existing number
def test_epic_link_uses_existing_issue(monkeypatch: pytest.MonkeyPatch) -> None:
    _, _, links = _patch(
        monkeypatch,
        open_issues=[{"number": 7, "title": "T", "url": URL7}],
        board=[_item(7)],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T", epic=42))
    assert links == [(42, 7)]


# 9. Existence-check queries OPEN issues only (closed dups not reused)
def test_issue_list_uses_state_open(monkeypatch: pytest.MonkeyPatch) -> None:
    calls, _, _ = _patch(
        monkeypatch,
        open_issues=[],
        create_stdout=URL9 + "\n",
        board=[],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    list_call = next(c for c in calls if c[:2] == ("issue", "list"))
    assert "--state" in list_call and "open" in list_call


# 10. `issue create` itself dies -> propagates WITHOUT the orphan warning
def test_create_failure_has_no_orphan_warning(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(
        monkeypatch,
        open_issues=[],
        board=[],
        fail_on=("issue", "create"),
    )
    with pytest.raises(SystemExit) as e:
        ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert e.value.code == 1
    err = capsys.readouterr().err
    assert "retry 'create' is safe" not in err


# 11. Follow-up failure on reuse path -> warning carries the EXISTING url
def test_reuse_failure_reports_existing_url(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(
        monkeypatch,
        open_issues=[{"number": 7, "title": "T", "url": URL7}],
        board=[_item(7)],
    )

    def boom(*a, **k):
        raise SystemExit(1)

    monkeypatch.setattr(ghp, "set_status", boom)
    with pytest.raises(SystemExit):
        ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T", status="Ready"))
    err = capsys.readouterr().err
    assert URL7 in err


# 12. URL extraction: noise around the URL; last wins
def test_url_extraction_noise_and_last_wins(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, st, _ = _patch(
        monkeypatch,
        open_issues=[],
        create_stdout=(
            "Warning: see https://github.com/o/r/issues/3 first\n"
            "https://github.com/o/r/issues/9\n"
        ),
        board=[],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert st == [("o", "o/r", 2, "pid", 9, "Todo")]


def test_url_extraction_failure_dies_with_dump(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(
        monkeypatch,
        open_issues=[],
        create_stdout="totally unexpected output",
        board=[],
    )
    with pytest.raises(SystemExit):
        ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    err = capsys.readouterr().err
    assert "totally unexpected output" in err


# 13. content=None / no number items -> skipped, not AttributeError
def test_on_board_skips_null_content() -> None:
    assert ghp.on_board_in([{"content": None}], 5) is False


def test_find_item_skips_null_content() -> None:
    it, items = ghp.find_item("o", "o/r", 2, 9, retries=1,
                              preset=[{"content": None}, _item(9)])
    assert it["content"]["number"] == 9
    assert items == [{"content": None}, _item(9)]


# 14. Existence-check guard: exactly --limit results -> die (truncation
# would make the check unreliable)
def test_issue_list_limit_guard(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    full = [
        {"number": i, "title": f"t{i}", "url": f"u{i}"} for i in range(500)
    ]
    _patch(monkeypatch, open_issues=full, board=[])
    with pytest.raises(SystemExit):
        ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert "--limit 500" in capsys.readouterr().err
