"""Tests for ghp.item_by_issue / find_item targeted lookup.

A single card is read through the issue's own projectItems (~2 GraphQL
points) instead of an item-list of the whole board (~1 point per row).
The full board is read only where WIP counting needs it.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import ghp


def graphql(payload):
    return subprocess.CompletedProcess(["gh"], 0, stdout=json.dumps(payload),
                                      stderr="")


def item_payload(nodes):
    return {"data": {"repository": {"issue": {"projectItems": {"nodes": nodes}}}}}


def node(item_id, project, fields):
    return {"id": item_id, "project": {"number": project},
            "fieldValues": {"nodes": [
                {"name": name, "field": {"name": field}} for field, name in fields]}}


def test_item_by_issue_reads_status_from_matching_project(monkeypatch):
    payload = item_payload([
        node("other", 5, [("Status", "Todo")]),
        node("mine", 7, [("Status", "In Progress"), ("Role", "x")]),
    ])
    monkeypatch.setattr(ghp, "gh", lambda *a, **k: graphql(payload))
    it = ghp.item_by_issue("o", "o/r", 7, 33)
    assert it["id"] == "mine"
    assert it["status"] == "In Progress"
    assert it["content"] == {"number": 33}


def test_item_by_issue_missing_project_returns_none(monkeypatch):
    payload = item_payload([node("other", 5, [])])
    monkeypatch.setattr(ghp, "gh", lambda *a, **k: graphql(payload))
    assert ghp.item_by_issue("o", "o/r", 7, 33) is None


def test_item_by_issue_missing_issue_returns_none(monkeypatch):
    monkeypatch.setattr(ghp, "gh",
                        lambda *a, **k: graphql({"data": {"repository": None}}))
    assert ghp.item_by_issue("o", "o/r", 7, 33) is None


def test_find_item_preset_does_not_call_network(monkeypatch):
    monkeypatch.setattr(ghp, "item_by_issue",
                        lambda *a: pytest.fail("network call on preset hit"))
    items = [{"id": "i1", "status": "Todo", "content": {"number": 1}}]
    item, got = ghp.find_item("o", "o/r", 7, 1, preset=items)
    assert item["id"] == "i1"
    assert got is items


def test_find_item_preset_miss_falls_back_to_targeted(monkeypatch):
    monkeypatch.setattr(ghp, "item_by_issue",
                        lambda *a: {"id": "i2", "status": "", "content": {"number": 2}})
    item, items = ghp.find_item("o", "o/r", 7, 2, retries=1,
                                preset=[{"id": "i1", "content": {"number": 1}}])
    assert item["id"] == "i2"
    assert items is None


def test_find_item_targeted_returns_item_and_no_board(monkeypatch):
    monkeypatch.setattr(ghp, "item_by_issue",
                        lambda *a: {"id": "i1", "status": "Todo",
                                    "content": {"number": 1}})
    item, items = ghp.find_item("o", "o/r", 7, 1, retries=1)
    assert item["id"] == "i1"
    assert items is None


def test_find_item_retries_then_dies(monkeypatch):
    calls = []
    monkeypatch.setattr(ghp, "item_by_issue", lambda *a: calls.append(1))
    monkeypatch.setattr(ghp.time, "sleep", lambda s: None)
    with pytest.raises(SystemExit):
        ghp.find_item("o", "o/r", 7, 1, retries=3)
    assert len(calls) == 3


def test_show_status_does_not_read_the_board(monkeypatch, capsys):
    monkeypatch.setattr(ghp, "project_items",
                        lambda *a: pytest.fail("full board read"))
    monkeypatch.setattr(ghp, "item_by_issue",
                        lambda *a: {"id": "i", "status": "In review",
                                    "content": {"number": 33}})
    ghp.show_status("o", "o/r", 7, 33)
    assert "In review" in capsys.readouterr().out


def test_set_status_done_does_not_read_the_board(monkeypatch):
    monkeypatch.setattr(ghp, "project_items",
                        lambda *a: pytest.fail("full board read"))
    monkeypatch.setattr(ghp, "status_options",
                        lambda *a: ({"done": "opt"}, "fid"))
    monkeypatch.setattr(ghp, "item_by_issue",
                        lambda *a: {"id": "i", "status": "",
                                    "content": {"number": 33}})
    monkeypatch.setattr(ghp, "gh", lambda *a, **k: subprocess.CompletedProcess(
        ["gh"], 0, stdout="", stderr=""))
    ghp.set_status("o", "o/r", 7, "pid", 33, "Done")


def test_set_status_in_progress_reads_board_once_for_wip(monkeypatch):
    reads = []
    monkeypatch.setattr(ghp, "project_items",
                        lambda *a: reads.append(1) or [])
    monkeypatch.setattr(ghp, "status_options",
                        lambda *a: ({"in progress": "opt"}, "fid"))
    monkeypatch.setattr(ghp, "item_by_issue",
                        lambda *a: {"id": "i", "status": "",
                                    "content": {"number": 33}})
    monkeypatch.setattr(ghp, "gh", lambda *a, **k: subprocess.CompletedProcess(
        ["gh"], 0, stdout="", stderr=""))
    ghp.set_status("o", "o/r", 7, "pid", 33, "In Progress")
    assert reads == [1]
