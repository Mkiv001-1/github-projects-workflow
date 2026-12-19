"""Tests for `ghp.py create` idempotency: existence-check by exact title
among open issues + orphan-reporting on follow-up failure.

Issue operations go through `gh api` (REST core quota) because
`gh issue *` uses GraphQL, shared with Projects. Same pattern as
test_ghp_status.py: gh-touching seams monkeypatched (`gh`,
`project_items`, `set_status`, `cmd_link`). No network.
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


def _issues_json(items: list[dict]) -> SimpleNamespace:
    return _resp("\n".join(json.dumps(x) for x in items))


def _item(num: int) -> dict:
    return {"content": {"number": num, "type": "Issue"}}


URL7 = "https://github.com/o/r/issues/7"
URL9 = "https://github.com/o/r/issues/9"
CREATED_JSON = json.dumps({"number": 9, "html_url": URL9})


def issue(num: int, title: str = "", url: str | None = None) -> dict:
    return {"number": num, "title": title or f"t{num}",
            "html_url": url or f"u{num}"}


def _patch(
    monkeypatch: pytest.MonkeyPatch,
    *,
    open_issues: list[dict],
    create_json: str | None = CREATED_JSON,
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
        if args[:1] == ("api",) and args[1].startswith("repos/o/r/issues?"):
            return _issues_json(open_issues)
        if args[:4] == ("api", "-X", "POST", "repos/o/r/issues"):
            assert create_json is not None, "unexpected issue create"
            return _resp(create_json)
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
        open_issues=[issue(5, "Other", "u5")],
        board=[],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert URL9 in capsys.readouterr().out
    assert calls[0][:1] == ("api",) and calls[0][1].startswith("repos/o/r/issues?")
    assert calls[1][:4] == ("api", "-X", "POST", "repos/o/r/issues")
    assert calls[2][:2] == ("project", "item-add")
    assert st == [("o", "o/r", 2, "pid", 9, "Todo")]


# 2. Reuse: exact-title open issue, already on board -> no create, no add,
#    and status NOT touched without explicit --status
def test_reuse_existing_on_board(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls, st, _ = _patch(
        monkeypatch,
        open_issues=[issue(7, "T", URL7)],
        board=[_item(7)],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    out = capsys.readouterr().out
    assert "reusing" in out and URL7 in out
    assert all(c[:4] != ("api", "-X", "POST", "repos/o/r/issues") for c in calls)
    assert all(c[:2] != ("project", "item-add") for c in calls)
    assert st == []  # no --status -> existing issue's status preserved


# 2b. Reuse WITH explicit --status -> applied to the existing issue
def test_reuse_with_explicit_status(monkeypatch: pytest.MonkeyPatch) -> None:
    _, st, _ = _patch(
        monkeypatch,
        open_issues=[issue(7, "T", URL7)],
        board=[_item(7)],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T", status="Ready"))
    assert st == [("o", "o/r", 2, "pid", 7, "Ready")]


# 3. Reuse + not on board -> item-add with the EXISTING issue's url
def test_reuse_not_on_board_adds_item(monkeypatch: pytest.MonkeyPatch) -> None:
    calls, st, _ = _patch(
        monkeypatch,
        open_issues=[issue(7, "T", URL7)],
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
        open_issues=[issue(5, "TX", "u5")],
        board=[],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert any(c[:4] == ("api", "-X", "POST", "repos/o/r/issues") for c in calls)


# 5. Two open dups with same title -> reuse the lowest number
def test_reuse_picks_lowest_number(monkeypatch: pytest.MonkeyPatch) -> None:
    _, st, _ = _patch(
        monkeypatch,
        open_issues=[issue(12, "T", "u12"), issue(7, "T", URL7)],
        board=[_item(7)],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T", status="Ready"))
    assert st == [("o", "o/r", 2, "pid", 7, "Ready")]


# 6. set_status dies after create -> stderr carries URL, exit propagates
def test_orphan_warning_on_set_status_failure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(monkeypatch, open_issues=[], board=[])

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
        open_issues=[issue(7, "T", URL7)],
        board=[_item(7)],
    )
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T", epic=42))
    assert links == [(42, 7)]


# 9. Existence-check queries OPEN issues, fully paginated
def test_issue_list_uses_state_open_and_paginates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls, _, _ = _patch(monkeypatch, open_issues=[], board=[])
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    list_call = next(c for c in calls if c[:1] == ("api",)
                     and c[1].startswith("repos/o/r/issues?"))
    assert "state=open" in list_call[1]
    assert "--paginate" in list_call


# 10. `issue create` itself dies -> propagates WITHOUT the orphan warning
def test_create_failure_has_no_orphan_warning(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(
        monkeypatch,
        open_issues=[],
        board=[],
        fail_on=("api", "-X", "POST", "repos/o/r/issues"),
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
        open_issues=[issue(7, "T", URL7)],
        board=[_item(7)],
    )

    def boom(*a, **k):
        raise SystemExit(1)

    monkeypatch.setattr(ghp, "set_status", boom)
    with pytest.raises(SystemExit):
        ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T", status="Ready"))
    err = capsys.readouterr().err
    assert URL7 in err


# 12. create reads number and url from the REST JSON response
def test_create_reads_json_response(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(monkeypatch, open_issues=[], board=[])
    ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))
    assert URL9 in capsys.readouterr().out


def test_create_malformed_json_dies(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _patch(monkeypatch, open_issues=[], board=[], create_json="not json")
    with pytest.raises(ValueError):
        ghp.cmd_create("o", "o/r", 2, "pid", _args(title="T"))


# 13. content=None / no number items -> skipped, not AttributeError
def test_on_board_skips_null_content() -> None:
    assert ghp.on_board_in([{"content": None}], 5) is False


def test_find_item_skips_null_content() -> None:
    it, items = ghp.find_item("o", "o/r", 2, 9, retries=1,
                              preset=[{"content": None}, _item(9)])
    assert it["content"]["number"] == 9
    assert items == [{"content": None}, _item(9)]


# 14. all_issues parses paginated JSONL and skips blank lines
def test_all_issues_parses_jsonl(monkeypatch: pytest.MonkeyPatch) -> None:
    out = "\n".join(json.dumps(x) for x in [{"number": 1}, {"number": 2}]) + "\n\n"
    monkeypatch.setattr(ghp, "gh", lambda *a, **k: _resp(out))
    assert [i["number"] for i in ghp.all_issues("o/r")] == [1, 2]


# 15. issue_create sends the body as a file, never as an inline argument
def test_issue_create_posts_body_from_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    body = tmp_path / "body.md"
    body.write_text("Привет", encoding="utf-8")
    calls: list[tuple] = []

    def fake_gh(*args, check=True):
        calls.append(args)
        return _resp(CREATED_JSON)

    monkeypatch.setattr(ghp, "gh", fake_gh)
    assert ghp.issue_create("o/r", "T", body_file=str(body)) == (9, URL9)
    assert f"body=@{body}" in calls[0]
