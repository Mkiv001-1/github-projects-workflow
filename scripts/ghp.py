#!/usr/bin/env python3
"""ghp — GitHub Projects lifecycle CLI for all C:\\git repos.

Wraps `gh` CLI. Fixes the manual-workflow pitfalls:
  * status set by NAME (option IDs resolved dynamically per project)
  * item-add -> item-list race handled with retry
  * epic <-> task linkage via "## Sub-tasks" tasklist in epic body
  * push -> verify -> comment enforced for doc comments

Config resolution (first hit wins):
  --repo/--project/--owner flags > ./ghp.json | ./.devin/ghp.json > env
Config file keys: {"owner": "...", "repo": "owner/name", "project": 5}

Subcommands:
  create TITLE [--body-file F] [--status NAME] [--epic N]
                                  (idempotent: reuses an open issue with
                                  an identical title; orphan URL reported
                                  on follow-up failure)
  board [--status NAME]           list items: num, status, title
  status NUM [NAME | --set NAME]  set board Status by name;
                                  NAME omitted -> print current status
  start NUM | review NUM | block NUM | done NUM [--comment-file F]
  check NUM PATTERN               tick first unchecked "- [ ]" line matching
  link EPIC TASK                  append "- [ ] #TASK" under ## Sub-tasks
  comment NUM --file F            add comment
  doc NUM PATH [--text S] [--ref REF]
                                  verify blob on origin (default branch or
                                  REF), comment URL
  rounds NUM [--cap N] [--escalate]
                                  count Skeptic Review verdicts on NUM;
                                  exit 2 when NEEDS REWORK >= cap (def 6)
  janitor [--fix] [--stale-days N]
                                  board hygiene: closed!=Done, open without
                                  status, duplicate open titles, stale active
  fields                          dump project fields + option ids
"""

import json
import os
import random
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

STATUS_FIELD_NAME = "status"
# Alias -> candidate option names, tried in order. Boards name the same
# concept differently ("Todo" vs "Backlog", "Review" vs "In review"), so
# one alias maps to a preference LIST, not a single name.
STATUS_ALIASES = {
    "in progress": ["in progress"], "inprogress": ["in progress"],
    "wip": ["in progress"],
    "review": ["review", "in review"], "in review": ["in review", "review"],
    "blocked": ["blocked"],
    "todo": ["todo", "backlog"], "backlog": ["backlog", "todo"],
    "ready": ["ready"], "done": ["done"],
}
# Non-canonical column names still resolvable on unmigrated boards, with
# the canon name they stand for. Resolution warns; it never stays silent.
LEGACY_STATUS = {"backlog": "Todo", "review": "In review"}


def legacy_status(resolved):
    """Canon name a legacy column stands for, or None."""
    return LEGACY_STATUS.get(resolved or "")


def warn_legacy_status(resolved):
    canon = legacy_status(resolved)
    if not canon:
        return
    print(f"ghp: warning: board column '{resolved.capitalize()}' is legacy; "
          f"canon requires '{canon}' (run scripts/migrate_board_status.py --dry-run)",
          file=sys.stderr)


def die(msg, code=1):
    print(f"ghp: error: {msg}", file=sys.stderr)
    sys.exit(code)


# Transient failures are retried with backoff: GitHub asking for a pause,
# DNS/connection hiccups, gateway 5xx. A primary rate limit needs the
# hourly reset - it is only waited out when the reset is seconds away.
RETRY_MARKERS = ("secondary rate limit", "abuse detection")
TRANSIENT_MARKERS = (
    "could not resolve host", "connection reset", "connection timed out",
    "tls handshake timeout", "i/o timeout", "operation timed out",
    "http 502", "http 503", "http 504", "bad gateway",
    "service unavailable", "gateway timeout",
)
PRIMARY_MARKERS = ("rate limit exceeded", "rate limit already exceeded")
RETRY_ATTEMPTS = 5
RETRY_MAX_WAIT = 60
PRIMARY_WAIT_CAP = 60


def retry_after(stderr):
    """Seconds from a 'Retry-After: N' hint, or None when absent."""
    m = re.search(r"retry[- ]after[:\s]+(\d+)", stderr or "", re.IGNORECASE)
    return int(m.group(1)) if m else None


def _jitter():
    """Up to a second of spread: parallel sessions must not retry in lockstep."""
    return random.uniform(0, 1)


def rate_limit_resources():
    """REST {core, graphql, ...} quota dicts; REST answers while GraphQL is spent."""
    try:
        r = subprocess.run(["gh", "api", "rate_limit"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        return json.loads(r.stdout or "{}").get("resources") or {}
    except Exception:
        return {}


def rate_limit_reset(res):
    resets = [(res.get(n) or {}).get("reset") for n in ("core", "graphql")]
    resets = [x for x in resets if x]
    return min(resets) if resets else None


def rate_limit_hint(res):
    """Reset times from the REST endpoint; it answers while GraphQL is spent."""
    parts = []
    for name in ("core", "graphql"):
        reset = (res.get(name) or {}).get("reset")
        if reset:
            at = time.strftime("%H:%M:%S", time.localtime(reset))
            parts.append(f"{name} resets {at}")
    return "; ".join(parts)


def gh(*args, check=True, attempts=RETRY_ATTEMPTS):
    wait = 5
    for attempt in range(1, attempts + 1):
        r = subprocess.run(["gh", *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return r
        err = (r.stderr or "").lower()
        secondary = any(m in err for m in RETRY_MARKERS)
        primary = not secondary and any(m in err for m in PRIMARY_MARKERS)
        transient = secondary or any(m in err for m in TRANSIENT_MARKERS)
        if primary:
            res = rate_limit_resources()
            reset = rate_limit_reset(res)
            left = (reset - time.time()) if reset else None
            if left is not None and left <= PRIMARY_WAIT_CAP and attempt < attempts:
                pause = int(left) + 2
                print(f"ghp: primary rate limit, waiting {pause}s for reset",
                      file=sys.stderr)
                time.sleep(pause)
                continue
            hint = rate_limit_hint(res)
            die(f"gh {' '.join(args)} -> primary rate limit"
                + (f" ({hint})" if hint else "")
                + f"\n{r.stderr.strip()}")
        if attempt == attempts or not transient:
            if not check:
                return r
            die(f"gh {' '.join(args)} -> {r.returncode}\n{r.stderr.strip()}")
        wait = min(retry_after(r.stderr) or wait, RETRY_MAX_WAIT)
        pause = wait + _jitter()
        print(f"ghp: transient error, retry {attempt}/{attempts - 1} "
              f"in {pause:.0f}s", file=sys.stderr)
        time.sleep(pause)
        wait = min(wait * 2, RETRY_MAX_WAIT)


def qualify_repo(owner, repo):
    """gh --repo needs OWNER/NAME; adapters may store a bare repo name."""
    if repo and owner and "/" not in repo:
        return f"{owner}/{repo}"
    return repo


def load_config(args):
    cfg = {}
    for p in ("ghp.json", os.path.join(".devin", "ghp.json")):
        if os.path.isfile(p):
            cfg = json.load(open(p, encoding="utf-8"))
            break
    owner = args.owner or cfg.get("owner") or os.environ.get("GHP_OWNER")
    repo = args.repo or cfg.get("repo") or os.environ.get("GHP_REPO")
    project = args.project or cfg.get("project") or os.environ.get("GHP_PROJECT")
    if not (owner and repo and project):
        die("need owner/repo/project: flags, ghp.json (.devin/), or GHP_* env")
    return owner, qualify_repo(owner, repo), int(project)


def project_id(owner, num):
    r = gh("project", "view", str(num), "--owner", owner, "--format", "json")
    return json.loads(r.stdout)["id"]


ITEM_LIST_LIMIT = 1000


def project_items(owner, num):
    # gh paginates internally up to --limit; 200 silently truncated boards
    # once a project grew past 200 items (audit 2026-11-27: #11 had 271).
    r = gh("project", "item-list", str(num), "--owner", owner,
           "--format", "json", "--limit", str(ITEM_LIST_LIMIT))
    items = json.loads(r.stdout)["items"]
    if len(items) >= ITEM_LIST_LIMIT:
        print(f"ghp: warning: item-list hit --limit {ITEM_LIST_LIMIT} — "
              f"board output may be truncated", file=sys.stderr)
    return items


def content_of(it):
    """Drafts and deleted rows have content=None. Never call .get on that."""
    return it.get("content") or {}


def item_by_issue(owner, repo, proj_num, issue_num):
    """One card via the issue's own projectItems: ~2 GraphQL points.

    -> {id, status, content:{number}} | None when the issue is not on the
    project. A full item-list costs about one point per board row, so this
    direct query is the cheap path for a single card. The project is
    matched by number: one issue can sit on several boards.
    """
    owner_name, repo_name = repo.split("/", 1)
    q = """query($owner:String!,$name:String!,$issue:Int!){
      rateLimit{cost remaining resetAt}
      repository(owner:$owner,name:$name){issue(number:$issue){
        projectItems(first:50){nodes{id project{number}
          fieldValues(first:50){nodes{
            ... on ProjectV2ItemFieldSingleSelectValue{
              name field{... on ProjectV2SingleSelectField{name}}}}}}}}}}"""
    r = gh("api", "graphql", "-f", f"query={q}",
           "-F", f"owner={owner_name}", "-F", f"name={repo_name}",
           "-F", f"issue={issue_num}")
    data = json.loads(r.stdout) if r.stdout else {}
    debug_rate_limit(data)
    nodes = ((((data.get("data") or {}).get("repository") or {})
              .get("issue") or {}).get("projectItems") or {}).get("nodes") or []
    for n in nodes:
        if (n.get("project") or {}).get("number") != proj_num:
            continue
        status = ""
        for fv in (n.get("fieldValues") or {}).get("nodes") or []:
            if ((fv.get("field") or {}).get("name") or "").lower() == STATUS_FIELD_NAME:
                status = fv.get("name") or ""
        return {"id": n["id"], "status": status, "content": {"number": issue_num}}
    return None


def find_item(owner, repo, num, issue_num, retries=10, preset=None):
    """Return (item, items). Read paths pass retries=1.

    preset is a board list already fetched in this command: when the issue
    is in it, no network read runs. Otherwise the card is queried by issue
    number (item_by_issue) instead of re-reading the whole board; items is
    then None, and callers that need WIP counting read the board once.
    Retries cover the item-add -> lookup race.
    """
    if preset is not None:
        for it in preset:
            if content_of(it).get("number") == issue_num:
                return it, preset
    for i in range(retries):
        it = item_by_issue(owner, repo, num, issue_num)
        if it:
            return it, None
        if i < retries - 1:
            time.sleep(1.5)
    die(f"issue #{issue_num} not on project {num} after {retries} tries")


def debug_rate_limit(data):
    """Print GraphQL cost/remaining under GHP_DEBUG; quiet otherwise."""
    if not os.environ.get("GHP_DEBUG"):
        return
    rl = ((data or {}).get("data") or {}).get("rateLimit") or {}
    if rl:
        print(f"ghp: graphql cost={rl.get('cost')} remaining={rl.get('remaining')} "
              f"resetAt={rl.get('resetAt')}", file=sys.stderr)


def status_options(owner, proj_id):
    """-> {normalized_option_name: option_id} for the Status field."""
    q = """query($id:ID!){rateLimit{cost remaining resetAt} node(id:$id){... on ProjectV2{
      fields(first:30){nodes{... on ProjectV2SingleSelectField{
        id name options{id name}}}}}}}"""
    r = gh("api", "graphql", "-f", f"query={q}", "-F", f"id={proj_id}")
    data = json.loads(r.stdout) if r.stdout else {}
    debug_rate_limit(data)
    fields = (((data.get("data") or {}).get("node") or {})
              .get("fields", {}).get("nodes") or [])
    for f in fields:
        if f.get("name", "").lower() == STATUS_FIELD_NAME:
            return {o["name"].strip().lower(): o["id"] for o in f["options"]}, f["id"]
    die(f"no '{STATUS_FIELD_NAME}' single-select field on project")


def resolve_status(opts, status_name):
    """opts = {normalized_name: option_id} -> option_id | None.

    Candidates: the literal name, then its alias preference list. Exact
    match across all candidates first, then a unique prefix/substring
    match ("in" -> "in progress")."""
    raw = status_name.strip().lower()
    candidates = [raw] + STATUS_ALIASES.get(raw, [])
    for want in candidates:
        if want in opts:
            return opts[want]
    for want in candidates:
        hits = [k for k in opts if k.startswith(want) or want in k]
        if len(hits) == 1:
            return opts[hits[0]]
    return None


def in_progress_count(items, override_num=None):
    """Count In Progress rows.

    override_num is a card just moved to In Progress. The list is the
    snapshot from before that edit, so this row is counted under the new
    column instead of its old one. A row already In Progress stays counted
    once.
    """
    count = 0
    seen = False
    for it in items:
        num = content_of(it).get("number")
        status = (it.get("status") or "").lower()
        if override_num is not None and num == override_num:
            status = "in progress"
            seen = True
        if status == "in progress":
            count += 1
    if override_num is not None and not seen:
        count += 1
    return count


def warn_wip(owner, proj_num, items=None, override_num=None):
    """Print when In Progress exceeds the canon limit of 2. Never fatal.

    Pass items already fetched in this command. A second item-list is
    another full board read and is how a status check turns into a loop.
    """
    if items is None:
        try:
            items = project_items(owner, proj_num)
        except SystemExit:
            print("ghp: warning: could not count In Progress", file=sys.stderr)
            return
    count = in_progress_count(items, override_num)
    if count > 2:
        print(f"ghp: warning: {count} items In Progress; limit is 2", file=sys.stderr)


def resolved_option_name(opts, opt_id):
    for name, oid in opts.items():
        if oid == opt_id:
            return name
    return None


def column_label(resolved, fallback):
    labels = {
        "todo": "Todo",
        "ready": "Ready",
        "in progress": "In Progress",
        "blocked": "Blocked",
        "in review": "In review",
        "done": "Done",
    }
    return labels.get(resolved, fallback)


def set_status(owner, repo, proj_num, proj_id, issue_num, status_name, preset=None):
    opts, field_id = status_options(owner, proj_id)
    opt_id = resolve_status(opts, status_name)
    if not opt_id:
        die(f"status '{status_name}' not found; options: {', '.join(opts)}")
    resolved = resolved_option_name(opts, opt_id)
    warn_legacy_status(resolved)
    item, items = find_item(owner, repo, proj_num, issue_num, preset=preset)
    gh("project", "item-edit", "--project-id", proj_id, "--id", item["id"],
       "--field-id", field_id, "--single-select-option-id", opt_id)
    print(f"#{issue_num} status -> {column_label(resolved, status_name)}")
    if resolved == "in progress":
        warn_wip(owner, proj_num, items, override_num=issue_num)


def show_status(owner, repo, proj_num, issue_num):
    """One targeted lookup. Prints one line. Does not retry with another query shape."""
    item, _items = find_item(owner, repo, proj_num, issue_num, retries=1)
    current = item.get("status") or ""
    warn_legacy_status(current.strip().lower())
    print(f"#{issue_num} status: {current or '(not set)'}")


# `gh issue *` in gh 2.102 talks to GraphQL, the same quota as Projects.
# Everything issue-related goes through `gh api` (REST core) instead.
def _tmp_text(text):
    import tempfile
    fd, path = tempfile.mkstemp(suffix=".md", text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def issue_get(repo, num, jq='.body // ""'):
    """One issue field via REST, not `gh issue view` (GraphQL)."""
    return gh("api", f"repos/{repo}/issues/{num}", "-q", jq).stdout


def issue_body(repo, num):
    return issue_get(repo, num)


def edit_body(repo, num, body):
    path = _tmp_text(body)
    try:
        gh("api", "-X", "PATCH", f"repos/{repo}/issues/{num}",
           "-F", f"body=@{path}")
    finally:
        os.unlink(path)


def issue_comment(repo, num, body=None, file=None):
    """Comment via REST; inline text goes through a UTF-8 temp file."""
    tmp = file is None
    path = _tmp_text(body or "") if tmp else file
    try:
        gh("api", "-X", "POST", f"repos/{repo}/issues/{num}/comments",
           "-F", f"body=@{path}")
    finally:
        if tmp:
            os.unlink(path)


def issue_create(repo, title, body=None, body_file=None):
    """-> (number, url) from the REST response: no URL scraping."""
    tmp = body_file is None
    path = _tmp_text(body or "") if tmp else body_file
    try:
        r = gh("api", "-X", "POST", f"repos/{repo}/issues",
               "-f", f"title={title}", "-F", f"body=@{path}")
    finally:
        if tmp:
            os.unlink(path)
    data = json.loads(r.stdout)
    return data["number"], data["html_url"]


def issue_close(repo, num):
    gh("api", "-X", "PATCH", f"repos/{repo}/issues/{num}", "-f", "state=closed")


def all_issues(repo, state="open"):
    """Every issue of the repo (REST, fully paginated). PRs are excluded:
    the issues endpoint returns pull requests too."""
    r = gh("api", f"repos/{repo}/issues?state={state}&per_page=100",
           "--paginate", "--jq", ".[] | select(.pull_request == null)")
    return [json.loads(line) for line in r.stdout.splitlines() if line.strip()]


def find_open_issue_by_title(repo, title):
    """-> {number,url} | None: exact title match among OPEN issues.
    Multiple hits (pre-existing dups) -> lowest number (the original)."""
    hits = [{"number": it["number"], "url": it["html_url"]}
            for it in all_issues(repo) if it.get("title") == title]
    return min(hits, key=lambda it: it["number"]) if hits else None


def on_board_in(items, issue_num):
    return any(content_of(it).get("number") == issue_num for it in items)


def cmd_create(owner, repo, proj_num, proj_id, a):
    existing = find_open_issue_by_title(repo, a.title)
    if existing:
        num, url = existing["number"], existing["url"]
        print(f"create: #{num} already exists (same title) — reusing {url}")
    else:
        num, url = issue_create(repo, a.title, a.body, a.body_file)
    try:
        # One list. A second list happens only after item-add, when the
        # card was absent from this snapshot and has to appear.
        preset = project_items(owner, proj_num)
        if not on_board_in(preset, num):
            gh("project", "item-add", str(proj_num), "--owner", owner,
               "--url", url)
            preset = None
        # reuse: don't clobber status unless --status given explicitly
        status = a.status or ("Todo" if not existing else None)
        if status:
            set_status(owner, repo, proj_num, proj_id, num, status, preset=preset)
        if a.epic:
            cmd_link(repo, a.epic, num)
    except SystemExit:
        print(f"ghp: warning: follow-up failed for {url}; "
              f"retry 'create' is safe (idempotent)", file=sys.stderr)
        raise
    print(url)


def cmd_link(repo, epic, task):
    body = issue_body(repo, epic)
    marker = "## Sub-tasks"
    line = f"- [ ] #{task}"
    if line in body:
        print(f"#{task} already linked in #{epic}")
        return
    if marker not in body:
        body += f"\n\n{marker}\n{line}\n"
    else:
        body = body.replace(marker, marker + "\n" + line, 1)
    edit_body(repo, epic, body)
    print(f"linked #{task} -> epic #{epic}")


def cmd_check(repo, num, pattern):
    body = issue_body(repo, num)
    lines, hit = body.splitlines(), False
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("- [ ]") and pattern.lower() in ln.lower():
            lines[i] = ln.replace("- [ ]", "- [x]", 1)
            hit = True
            break
    if not hit:
        die(f"no unchecked item matching '{pattern}' in #{num}")
    edit_body(repo, num, "\n".join(lines) + "\n")
    print(f"#{num}: checked '{pattern}'")


def board_sort_key(it):
    return content_of(it).get("number") or 0


def cmd_board(owner, proj_num, only=None):
    items = project_items(owner, proj_num)
    for it in sorted(items, key=board_sort_key):
        st = it.get("status") or "-"
        if only and st.lower() != only.lower():
            continue
        c = content_of(it)
        num = c.get("number")
        label = f"#{num}" if num else "draft"
        print(f"{label:<5} {st:<12} {(c.get('title') or '')[:75]}")
    if not only:
        warn_wip(owner, proj_num, items)


def default_branch(repo):
    return gh("api", f"repos/{repo}", "-q", ".default_branch").stdout.strip()


def cmd_doc(owner, repo, num, path, text, ref=None):
    ref = ref or default_branch(repo)
    r = gh("api", "--method", "GET", f"repos/{repo}/contents/{path}",
           "-f", f"ref={ref}", "-q", ".html_url", check=False)
    if r.returncode != 0 or "blob" not in r.stdout:
        die(f"{path} not found on origin at '{ref}' — push first "
            f"(push -> verify -> comment)")
    url = r.stdout.strip()
    body = f"{text or 'Docs'}: {url}"
    issue_comment(repo, num, body=body)
    print(f"#{num} <- {url}")


def cmd_done(owner, repo, proj_num, proj_id, num, comment_file):
    if comment_file:
        issue_comment(repo, num, file=comment_file)
    set_status(owner, repo, proj_num, proj_id, num, "Done")
    issue_close(repo, num)
    print(f"#{num} Done + closed")


# A skeptic round leaves evidence in issue comments in two formats:
#   heading:  "## Skeptic Review [rN] — VERDICT"  (authoritative)
#   echo:     "Skeptic rN VERDICT ..."            (implementor summaries)
# Both are line-anchored — mid-prose mentions ("the skeptic review -
# pass criteria") don't count. Round identity = its rN slot (F-011:
# dedupe identity); a heading without rN starts a NEW round — comments
# are processed chronologically and a verdict heading always precedes
# its own round's echoes. Echoes never overwrite a heading-sourced slot.
HEAD_RE = re.compile(
    r"^\s*#{1,6}\s+skeptic\s+review\s*(?:r(\d+))?\s*[:—–-]+\s*"
    r"(PASS|NEEDS[\s_-]+REWORK|FAIL)\b",
    re.I | re.M)
SUMM_RE = re.compile(
    r"^\s*skeptic\s+r(\d+)\s*[—–-]?\s*(PASS|NEEDS[\s_-]+REWORK|FAIL)\b",
    re.I | re.M)


def _norm_verdict(v):
    return " ".join(v.split()).upper()


FENCE_RE = re.compile(r"```.*?```", re.S)


def count_rounds(comments):
    """comments = [body, ...] in chronological order ->
    (slots {round_no: verdict}, heading_sourced {round_no}).

    Matches within a comment are processed in TEXTUAL order — a verdict
    heading following a `Skeptic rN` recap claims the NEXT slot, it does
    not steal the recapped round's slot. Heading verdicts are
    authoritative over echoes for the same slot; echoes fill gaps only.
    Fenced code blocks are stripped — a quoted verdict template is not a
    verdict."""
    slots, heading_slots = {}, set()
    for body in comments:
        body = FENCE_RE.sub("", body)
        matches = ([(m.start(), m, True) for m in HEAD_RE.finditer(body)]
                   + [(m.start(), m, False) for m in SUMM_RE.finditer(body)])
        for _, m, is_head in sorted(matches, key=lambda t: t[0]):
            v = _norm_verdict(m.group(2))
            n = int(m.group(1)) if m.group(1) else None
            if is_head:
                if n is None:
                    n = (max(slots) if slots else 0) + 1
                slots[n] = v
                heading_slots.add(n)
            else:
                slots.setdefault(n, v)  # echo: fill gaps, never override
    return slots, heading_slots


def issue_comments(repo, num):
    """-> [body, ...] chronological (dies on gh failure).

    `--paginate --jq '.[]'` emits one compact JSON object per page-item —
    works on gh < 2.48 which lacks `--slurp`. Real newlines in bodies
    stay escaped as \\n, so line-wise parsing is safe (keep the strip()
    guard — never parse via bare .split('\\n')). Do NOT use `--jq 'add'`:
    it merges page objects into one dict, breaking the shape."""
    r = gh("api", f"repos/{repo}/issues/{num}/comments",
           "--paginate", "--jq", ".[]")
    return [json.loads(line)["body"]
            for line in r.stdout.splitlines() if line.strip()]


def issue_state(repo, num):
    """-> 'OPEN' | 'CLOSED' | ... — dies (SystemExit) on gh failure."""
    return issue_get(repo, num, jq=".state").strip().upper()


def cmd_rounds(owner, repo, proj_num, proj_id, num, cap, escalate):
    """Count skeptic verdict comments on an issue. Cap NEEDS-REWORK loops:
    after `cap` rework rounds the loop escalates to a human instead of
    cycling silently (same spirit as the self-heal cap). Only verdicts
    posted in a recognized format are counted — a verdict living only in
    a review doc is invisible here (post the heading). On a CLOSED issue
    the cap is informational only (exit 0, no mutation)."""
    comments = issue_comments(repo, num)
    slots, _ = count_rounds(comments)
    counts = {"PASS": 0, "NEEDS REWORK": 0, "FAIL": 0}
    for v in slots.values():
        counts[v] += 1
    nr = counts["NEEDS REWORK"]
    nxt = (max(slots) if slots else 0) + 1
    capped = nr >= cap
    state = None
    if capped:
        try:
            state = issue_state(repo, num)
        except SystemExit:
            state = "OPEN"  # conservative: treat unreachable as open
    head = (f"#{num} skeptic rounds: NEEDS_REWORK={nr} PASS={counts['PASS']} "
            f"FAIL={counts['FAIL']} — next review = r{nxt} (cap {cap})")
    if capped and state == "CLOSED":
        head += " — cap reached, issue closed (informational)"
    print(head)
    if capped and state != "CLOSED":
        msg = (f"skeptic round cap reached ({nr} NEEDS REWORK >= {cap}) — "
               f"escalate to human; do NOT launch another rework cycle")
        if escalate:
            try:
                set_status(owner, repo, proj_num, proj_id, num, "Blocked")
                print(f"#{num} -> Blocked")
            except SystemExit:
                print("warn: board escalation failed: could not set Blocked; "
                      "only the escalation comment/evidence path may still succeed")
            try:
                issue_comment(repo, num, body=f"**Round cap:** {msg}")
                print(f"#{num} escalation comment posted")
            except SystemExit:
                print("warn: escalation comment failed")
        print(msg)
        sys.exit(2)


# ---------------------------------------------------------------------------
# janitor — deterministic board hygiene audit (no LLM)

JANITOR_ACTIVE = {"in progress", "in review", "review", "blocked"}


def _norm_title(t):
    return " ".join(re.sub(r"[^0-9a-zа-я]+", " ", (t or "").lower()).split())


def _parse_iso(ts):
    """GitHub ISO timestamp ('2026-11-17T10:00:00Z') -> epoch seconds | None.

    None on missing/unparseable input — callers must skip rather than
    treat age as infinite."""
    if not ts:
        return None
    try:
        from datetime import datetime, timezone
        return datetime.fromisoformat(
            ts.replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return None


def analyze_board(items, issues, now_ts, stale_days=14):
    """Pure board-hygiene analysis — unit-tested without gh.

    items: project item dicts [{content:{number,title}, status}]
    issues: {number: {state, updatedAt, title}} for the repo's issues
    -> {"closed_not_done": [(num, status, title)],
        "open_no_status": [(num, title)],
        "dup_open_titles": [(norm_title, [nums])],
        "stale_active": [(num, status, age_days, title)]}
    """
    findings = {"closed_not_done": [], "open_no_status": [],
                "dup_open_titles": [], "stale_active": []}
    by_num = {}
    for it in items:
        c = it.get("content") or {}
        n = c.get("number")
        if n:
            by_num[n] = {"status": (it.get("status") or "").strip(),
                         "title": c.get("title", "")}
    open_titles = {}
    for n, meta in sorted(by_num.items()):
        iss = issues.get(n)
        if not iss:
            continue  # cross-repo item or unresolved content — not ours
        state = (iss.get("state") or "").upper()
        st = meta["status"]
        if state == "CLOSED":
            if st.lower() != "done":
                findings["closed_not_done"].append((n, st or "-", meta["title"]))
        elif state == "OPEN":
            if not st:
                findings["open_no_status"].append((n, meta["title"]))
            elif st.lower() in JANITOR_ACTIVE:
                updated = _parse_iso(iss.get("updatedAt"))
                if updated is not None:
                    age = (now_ts - updated) / 86400
                    if age >= stale_days:
                        findings["stale_active"].append(
                            (n, st, int(age), meta["title"]))
            open_titles.setdefault(
                _norm_title(iss.get("title") or meta["title"]), []).append(n)
    for norm, nums in sorted(open_titles.items()):
        if norm and len(nums) > 1:
            findings["dup_open_titles"].append((norm, sorted(nums)))
    return findings


def cmd_janitor(owner, repo, proj_num, proj_id, fix, stale_days):
    items = project_items(owner, proj_num)
    issues = {x["number"]: {"state": (x.get("state") or "").upper(),
                            "updatedAt": x.get("updated_at"),
                            "title": x.get("title")}
              for x in all_issues(repo, "all")}
    f = analyze_board(items, issues, time.time(), stale_days)

    print(f"janitor: {len(items)} board items, {len(issues)} issues")
    if f["closed_not_done"]:
        print(f"\nCLOSED but board status != Done ({len(f['closed_not_done'])}):")
        for n, st, title in f["closed_not_done"]:
            print(f"  #{n:<4} {st:<12} {title[:70]}")
    if f["open_no_status"]:
        print(f"\nOPEN without board status ({len(f['open_no_status'])}):")
        for n, title in f["open_no_status"]:
            print(f"  #{n:<4} {title[:70]}")
    if f["dup_open_titles"]:
        print(f"\nDuplicate OPEN titles ({len(f['dup_open_titles'])}):")
        for norm, nums in f["dup_open_titles"]:
            print(f"  {nums} {norm[:70]}")
    if f["stale_active"]:
        print(f"\nStale active items (>{stale_days}d without update, "
              f"{len(f['stale_active'])}):")
        for n, st, age, title in f["stale_active"]:
            print(f"  #{n:<4} {st:<12} {age:>3}d {title[:60]}")

    if fix and f["closed_not_done"]:
        print(f"\n--fix: setting {len(f['closed_not_done'])} closed items -> Done")
        # Reuse the already-fetched board snapshot: one mutation per item,
        # no per-item board re-fetch (a 272-item list costs ~100x a mutation
        # and exhausts the hourly GraphQL budget mid-run).
        opts, field_id = status_options(owner, proj_id)
        done_id = resolve_status(opts, "Done")
        if not done_id:
            die("no 'Done' status option on project")
        id_by_num = {(it.get("content") or {}).get("number"): it.get("id")
                     for it in items}
        ok = fail = 0
        for n, _, _ in f["closed_not_done"]:
            item_id = id_by_num.get(n)
            if not item_id:
                print(f"  warn: #{n} not on board, skipped", file=sys.stderr)
                fail += 1
                continue
            try:
                gh("project", "item-edit", "--project-id", proj_id,
                   "--id", item_id, "--field-id", field_id,
                   "--single-select-option-id", done_id)
                print(f"  #{n} -> Done")
                ok += 1
            except SystemExit:
                print(f"  warn: could not set #{n}", file=sys.stderr)
                fail += 1
            time.sleep(1)
        print(f"--fix: {ok} updated, {fail} failed/skipped")
    total = sum(len(v) for v in f.values())
    print(f"\njanitor: {total} finding(s)"
          + (" — fixable with --fix: closed_not_done"
             if f["closed_not_done"] and not fix else ""))


def cmd_fields(owner, proj_id):
    q = """query($id:ID!){rateLimit{cost remaining resetAt} node(id:$id){... on ProjectV2{
      fields(first:30){nodes{... on ProjectV2SingleSelectField{
        id name options{id name}} ... on ProjectV2Field{id name}}}}}}"""
    r = gh("api", "graphql", "-f", f"query={q}", "-F", f"id={proj_id}")
    data = json.loads(r.stdout)
    debug_rate_limit(data)
    for f in data["data"]["node"]["fields"]["nodes"]:
        print(f"{f['id']}  {f['name']}")
        for o in f.get("options", []):
            print(f"    {o['id']}  {o['name']}")


def needs_project_id(a):
    """Read paths do not call `gh project view`. Only a mutation needs the node id."""
    if a.cmd in ("create", "done", "fields", "start", "review", "block"):
        return True
    if a.cmd == "status":
        return (a.name or a.set_name) is not None
    if a.cmd == "rounds":
        return bool(a.escalate)
    if a.cmd == "janitor":
        return bool(a.fix)
    return False


def main():
    import argparse
    p = argparse.ArgumentParser(prog="ghp", description=__doc__.splitlines()[0])
    p.add_argument("--owner"); p.add_argument("--repo"); p.add_argument("--project", type=int)
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create"); c.add_argument("title")
    c.add_argument("--body"); c.add_argument("--body-file")
    c.add_argument("--status"); c.add_argument("--epic", type=int)

    b = sub.add_parser("board"); b.add_argument("--status")

    s = sub.add_parser("status"); s.add_argument("num", type=int)
    s.add_argument("name", nargs="?")
    s.add_argument("--set", "-s", dest="set_name",
                   help="alias for positional NAME (agents keep trying it)")

    for name, st in (("start", "In Progress"), ("review", "In review"),
                     ("block", "Blocked")):
        x = sub.add_parser(name); x.add_argument("num", type=int); x.set_defaults(_st=st)

    d = sub.add_parser("done"); d.add_argument("num", type=int)
    d.add_argument("--comment-file")

    k = sub.add_parser("check"); k.add_argument("num", type=int); k.add_argument("pattern")
    l = sub.add_parser("link"); l.add_argument("epic", type=int); l.add_argument("task", type=int)

    m = sub.add_parser("comment"); m.add_argument("num", type=int); m.add_argument("--file", required=True)

    r_ = sub.add_parser("rounds"); r_.add_argument("num", type=int)
    r_.add_argument("--cap", type=int, default=6)
    r_.add_argument("--escalate", action="store_true")

    o = sub.add_parser("doc"); o.add_argument("num", type=int); o.add_argument("path")
    o.add_argument("--text")
    o.add_argument("--ref", help="branch or sha to verify (default: repo default branch)")

    jn = sub.add_parser("janitor")
    jn.add_argument("--fix", action="store_true",
                    help="set board status Done on closed issues")
    jn.add_argument("--stale-days", type=int, default=14)

    sub.add_parser("fields")

    a = p.parse_args()
    owner, repo, proj_num = load_config(a)
    pid = project_id(owner, proj_num) if needs_project_id(a) else None

    if a.cmd == "create":
        cmd_create(owner, repo, proj_num, pid, a)
    elif a.cmd == "board":
        cmd_board(owner, proj_num, a.status)
    elif a.cmd == "status":
        name = a.name or a.set_name
        if name is None:
            show_status(owner, repo, proj_num, a.num)
        else:
            set_status(owner, repo, proj_num, pid, a.num, name)
    elif a.cmd in ("start", "review", "block"):
        set_status(owner, repo, proj_num, pid, a.num, a._st)
    elif a.cmd == "done":
        cmd_done(owner, repo, proj_num, pid, a.num, a.comment_file)
    elif a.cmd == "check":
        cmd_check(repo, a.num, a.pattern)
    elif a.cmd == "link":
        cmd_link(repo, a.epic, a.task)
    elif a.cmd == "comment":
        issue_comment(repo, a.num, file=a.file)
        print(f"#{a.num} commented")
    elif a.cmd == "doc":
        cmd_doc(owner, repo, a.num, a.path, a.text, a.ref)
    elif a.cmd == "rounds":
        cmd_rounds(owner, repo, proj_num, pid, a.num, a.cap, a.escalate)
    elif a.cmd == "janitor":
        cmd_janitor(owner, repo, proj_num, pid, a.fix, a.stale_days)
    elif a.cmd == "fields":
        cmd_fields(owner, pid)


if __name__ == "__main__":
    main()
