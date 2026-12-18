#!/usr/bin/env python3
"""Bring a GitHub Project Status field to the canonical six columns.

Canonical order: Todo, Ready, In Progress, Blocked, In review, Done.
Existing options are renamed in place when their id is sent back
(Backlog -> Todo, Review -> In review, "In progress" -> "In Progress").
Unknown extra options stay after Done so items on them are not dropped.

    python migrate_board_status.py --dry-run
    python migrate_board_status.py --apply

Config: --owner/--repo/--project, else ghp.json or .devin/ghp.json in cwd.
"""

import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CANON = ["Todo", "Ready", "In Progress", "Blocked", "In review", "Done"]
# Normalized existing name -> canonical name.
RENAME = {
    "todo": "Todo",
    "backlog": "Todo",
    "ready": "Ready",
    "in progress": "In Progress",
    "blocked": "Blocked",
    "in review": "In review",
    "review": "In review",
    "done": "Done",
}
DEFAULT_COLORS = {
    "Todo": "GRAY",
    "Ready": "BLUE",
    "In Progress": "YELLOW",
    "Blocked": "RED",
    "In review": "PURPLE",
    "Done": "GREEN",
}


def die(msg, code=1):
    print(f"migrate_board_status: {msg}", file=sys.stderr)
    sys.exit(code)


def gh(*args, check=True, input_bytes=None):
    r = subprocess.run(
        ["gh", *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace", input=input_bytes,
    )
    if check and r.returncode != 0:
        die(f"gh {' '.join(args[:6])} -> {r.returncode}\n{r.stderr.strip()}")
    return r


def load_config():
    cfg = {}
    for path in ("ghp.json", os.path.join(".devin", "ghp.json")):
        if os.path.isfile(path):
            cfg = json.load(open(path, encoding="utf-8"))
            break
    owner = cfg.get("owner")
    repo = cfg.get("repo")
    project = cfg.get("project")
    if not (owner and project):
        die("need owner and project in ghp.json or .devin/ghp.json")
    return owner, repo, int(project)


def plan_options(existing):
    """existing: [{id,name,color,description}] -> (ordered options, rename map).

    Options in the result keep `id` when one already exists. New canonical
    columns omit `id`. `rename` maps an old display name to the new one.
    """
    by_canon = {}
    extras = []
    rename = {}
    for opt in existing:
        key = opt["name"].strip().lower()
        canon = RENAME.get(key)
        if canon is None:
            extras.append(opt)
            continue
        rename[opt["name"]] = canon
        current = by_canon.get(canon)
        if current is None or opt["name"] == canon:
            by_canon[canon] = opt
    ordered = []
    for name in CANON:
        src = by_canon.get(name)
        ordered.append({
            "id": src["id"] if src else None,
            "name": name,
            "color": (src or {}).get("color") or DEFAULT_COLORS[name],
            "description": (src or {}).get("description") or "",
        })
    for opt in extras:
        ordered.append({
            "id": opt["id"],
            "name": opt["name"],
            "color": opt.get("color") or "GRAY",
            "description": opt.get("description") or "",
        })
    return ordered, rename


def already(existing, ordered):
    names = [o["name"] for o in existing]
    want = [o["name"] for o in ordered]
    return names == want


def project_node(owner, number):
    q = """
    query($login:String!,$n:Int!){
      user(login:$login){
        projectV2(number:$n){
          id
          fields(first:30){ nodes{
            ... on ProjectV2SingleSelectField { id name options { id name color description } }
          } }
        }
      }
    }
    """
    r = gh("api", "graphql", "-f", f"query={q}", "-f", f"login={owner}", "-F", f"n={number}")
    node = json.loads(r.stdout)["data"]["user"]["projectV2"]
    if not node:
        die(f"project #{number} not visible for {owner}")
    return node


def status_field(node):
    for field in node["fields"]["nodes"]:
        if field and (field.get("name") or "").lower() == "status":
            return field
    die("no Status field")


def items(owner, number):
    r = gh("project", "item-list", str(number), "--owner", owner,
           "--format", "json", "--limit", "1000")
    return json.loads(r.stdout)["items"]


def apply_field(field_id, ordered):
    options = []
    for opt in ordered:
        row = {
            "name": opt["name"],
            "color": opt["color"],
            "description": opt["description"] or "",
        }
        if opt["id"]:
            row["id"] = opt["id"]
        options.append(row)
    query = """
    mutation($input: UpdateProjectV2FieldInput!){
      updateProjectV2Field(input:$input){
        projectV2Field { ... on ProjectV2SingleSelectField { options { id name } } }
      }
    }
    """
    payload = {
        "query": query,
        "variables": {"input": {"fieldId": field_id, "name": "Status",
                                 "singleSelectOptions": options}},
    }
    r = gh("api", "graphql", "--input", "-", input_bytes=json.dumps(payload))
    data = json.loads(r.stdout)
    if data.get("errors"):
        die(json.dumps(data["errors"], ensure_ascii=False))
    return data["data"]["updateProjectV2Field"]["projectV2Field"]["options"]


def main():
    apply = "--apply" in sys.argv
    owner, _repo, number = load_config()
    node = project_node(owner, number)
    field = status_field(node)
    existing = field["options"]
    ordered, rename = plan_options(existing)
    print(f"project #{number} {owner}")
    print("before:", ", ".join(o["name"] for o in existing))
    print("after: ", ", ".join(o["name"] for o in ordered))
    renamed = [f"{a} -> {b}" for a, b in rename.items() if a != b]
    if renamed:
        print("rename:", "; ".join(renamed))
    if already(existing, ordered):
        print("already canonical")
        return
    if not apply:
        print("dry-run (pass --apply to mutate)")
        return
    if "--field-only" in sys.argv:
        new_opts = apply_field(field["id"], ordered)
        print("live:  ", ", ".join(o["name"] for o in new_opts))
        print("field-only: item statuses not rewritten")
        for opt in new_opts:
            print(f"  {opt['name']} {opt['id']}")
        return
    before = items(owner, number)
    new_opts = apply_field(field["id"], ordered)
    print("live:  ", ", ".join(o["name"] for o in new_opts))
    # Re-read ids. Renames need item updates when GitHub minted new ids
    # or the display name changed.
    id_by_old = {o["name"]: o["id"] for o in existing}
    id_by_new = {o["name"]: o["id"] for o in new_opts}
    need = False
    for old_name, new_name in rename.items():
        if old_name != new_name or id_by_old.get(old_name) != id_by_new.get(new_name):
            need = True
    if not need:
        print("option ids kept; item statuses left in place")
        for opt in new_opts:
            print(f"  {opt['name']} {opt['id']}")
        return
    # Name changed, or ids regenerated: set every item from the snapshot.
    field_id = status_field(project_node(owner, number))["id"]
    n = 0
    for it in before:
        content = it.get("content") or {}
        num = content.get("number")
        old = it.get("status")
        if not num or not old:
            continue
        new_name = rename.get(old, old)
        opt = next((o for o in new_opts if o["name"].lower() == new_name.lower()), None)
        if not opt:
            print(f"  skip #{num}: {old}")
            continue
        if id_by_old.get(old) == opt["id"] and old == new_name:
            continue
        gh("project", "item-edit", "--id", it["id"], "--project-id", node["id"],
           "--field-id", field_id, "--single-select-option-id", opt["id"])
        if old != new_name:
            print(f"  #{num} {old} -> {new_name}")
        n += 1
        time.sleep(0.25)
    print(f"reset {n} item(s)")
    for opt in new_opts:
        print(f"  {opt['name']} {opt['id']}")


if __name__ == "__main__":
    main()
