import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from migrate_board_status import items_needing_reset, load_config, parse_args, plan_options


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


def test_collapsed_backlog_card_is_moved_onto_todo():
    ordered, rename = plan_options([
        opt("Backlog", "id-b"), opt("Todo", "id-t"), opt("Done", "id-d"),
    ])
    assert next(o for o in ordered if o["name"] == "Todo")["id"] == "id-t"
    assert rename["Backlog"] == "Todo"
    before = [
        {"id": "item-b", "status": "Backlog", "content": {"number": 3}},
        {"id": "item-t", "status": "Todo", "content": {"number": 4}},
    ]
    id_by_old = {"Backlog": "id-b", "Todo": "id-t", "Done": "id-d"}
    new_opts = [{"name": o["name"], "id": o["id"] or ("new-" + o["name"])} for o in ordered]
    pending = items_needing_reset(before, rename, id_by_old, new_opts)
    moved = [it["content"]["number"] for it, _opt, _old, _new in pending]
    assert moved == [3]


def test_owner_flag_overrides_the_config_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "ghp.json").write_text(
        '{"owner": "file", "repo": "file/x", "project": 1}', encoding="utf-8")
    args = parse_args(["--owner", "cli", "--project", "9"])
    owner, repo, number = load_config(args)
    assert (owner, repo, number) == ("cli", "file/x", 9)


def test_keeps_unknown_extra_at_end():
    ordered, _rename = plan_options([opt("Todo"), opt("Paused", "id-p")])
    assert ordered[-1]["name"] == "Paused"
    assert ordered[-1]["id"] == "id-p"
