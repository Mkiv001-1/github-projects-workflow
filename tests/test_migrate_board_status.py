import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from migrate_board_status import plan_options


def opt(name, oid=None, color="GRAY"):
    return {"id": oid or ("id-" + name), "name": name, "color": color, "description": ""}


def test_adds_missing_columns_in_canon_order():
    ordered, rename = plan_options([
        opt("Todo"), opt("In Progress"), opt("Done"),
    ])
    assert [o["name"] for o in ordered] == [
        "Todo", "Ready", "In Progress", "Blocked", "In review", "Done",
    ]
    assert ordered[0]["id"] == "id-Todo"
    assert ordered[1]["id"] is None
    assert rename["Todo"] == "Todo"


def test_renames_backlog_and_review():
    ordered, rename = plan_options([
        opt("Backlog", "id-b"), opt("Ready"), opt("In progress", "id-wip"),
        opt("Blocked"), opt("Review", "id-r"), opt("Done"),
    ])
    assert [o["name"] for o in ordered][:6] == [
        "Todo", "Ready", "In Progress", "Blocked", "In review", "Done",
    ]
    assert ordered[0]["id"] == "id-b"
    assert ordered[2]["id"] == "id-wip"
    assert ordered[4]["id"] == "id-r"
    assert rename["Backlog"] == "Todo"
    assert rename["Review"] == "In review"
    assert rename["In progress"] == "In Progress"


def test_keeps_unknown_extra_at_end():
    ordered, _rename = plan_options([opt("Todo"), opt("Paused", "id-p")])
    assert ordered[-1]["name"] == "Paused"
    assert ordered[-1]["id"] == "id-p"
