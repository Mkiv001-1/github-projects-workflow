"""Tests for ghp.resolve_status — alias/candidate status resolution.

Boards name the same concept differently ("Todo" vs "Backlog",
"Review" vs "In review"); a single alias->name map broke on foreign
boards (F-017 class). Candidates are tried in order: literal name
first, then the alias preference list.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from ghp import (
    board_sort_key, column_label, in_progress_count, needs_project_id,
    qualify_repo, resolve_status, resolved_option_name, warn_legacy_status,
)

TODO_BOARD = {"todo": "id-todo", "in progress": "id-wip", "done": "id-done"}
BACKLOG_BOARD = {"backlog": "id-back", "in progress": "id-wip",
                 "in review": "id-rev", "done": "id-done"}


def test_literal_name_matches_its_own_board():
    assert resolve_status(TODO_BOARD, "todo") == "id-todo"
    assert resolve_status(BACKLOG_BOARD, "backlog") == "id-back"


def test_todo_alias_falls_through_to_backlog_board():
    assert resolve_status(BACKLOG_BOARD, "todo") == "id-back"


def test_backlog_alias_falls_through_to_todo_board():
    assert resolve_status(TODO_BOARD, "backlog") == "id-todo"


def test_review_resolves_in_review_option():
    assert resolve_status(BACKLOG_BOARD, "review") == "id-rev"


def test_wip_alias():
    assert resolve_status(TODO_BOARD, "wip") == "id-wip"


def test_unique_prefix_match():
    assert resolve_status(TODO_BOARD, "don") == "id-done"


def test_single_hit_prefix_is_forgiving():
    # "in" -> "in progress" is a deliberate forgiving match
    assert resolve_status(TODO_BOARD, "in") == "id-wip"


def test_ambiguous_prefix_returns_none():
    both = {"in progress": "a", "in review": "b"}
    assert resolve_status(both, "in") is None


def test_unknown_status_returns_none():
    assert resolve_status(TODO_BOARD, "bogus") is None


def test_in_progress_count_includes_the_card_just_moved():
    items = [
        {"content": {"number": 1}, "status": "In Progress"},
        {"content": {"number": 2}, "status": "In Progress"},
        {"content": {"number": 17}, "status": "Todo"},
        {"content": None, "status": "Todo"},
    ]
    assert in_progress_count(items) == 2
    assert in_progress_count(items, override_num=17) == 3
    assert in_progress_count(items, override_num=1) == 2


def test_wip_alias_resolves_to_the_in_progress_column():
    opt = resolve_status(TODO_BOARD, "wip")
    resolved = resolved_option_name(TODO_BOARD, opt)
    assert resolved == "in progress"
    assert column_label(resolved, "wip") == "In Progress"


def test_board_sort_key_survives_a_draft():
    assert board_sort_key({"content": None}) == 0
    assert board_sort_key({}) == 0


def test_status_read_does_not_need_a_project_view():
    read = type("A", (), {"cmd": "status", "name": None, "set_name": None})()
    write = type("A", (), {"cmd": "status", "name": "wip", "set_name": None})()
    board = type("A", (), {"cmd": "board"})()
    assert needs_project_id(read) is False
    assert needs_project_id(write) is True
    assert needs_project_id(board) is False


def test_sparse_board_does_not_emulate_missing_review_status():
    assert resolve_status(TODO_BOARD, "review") is None
    assert resolve_status(TODO_BOARD, "blocked") is None


def test_legacy_backlog_column_warns_and_names_todo(capsys):
    warn_legacy_status("backlog")
    err = capsys.readouterr().err
    assert "legacy" in err
    assert "Todo" in err


def test_legacy_review_column_warns_and_names_in_review(capsys):
    warn_legacy_status("review")
    err = capsys.readouterr().err
    assert "legacy" in err
    assert "In review" in err


def test_canonical_column_does_not_warn(capsys):
    warn_legacy_status("in review")
    warn_legacy_status(None)
    assert capsys.readouterr().err == ""


def test_bare_repo_is_qualified_with_owner():
    assert qualify_repo("Mkiv001-1", "pdf_manager") == "Mkiv001-1/pdf_manager"
    assert qualify_repo("Mkiv001-1", "Mkiv001-1/pdf_manager") == "Mkiv001-1/pdf_manager"
    assert qualify_repo(None, "pdf_manager") == "pdf_manager"
