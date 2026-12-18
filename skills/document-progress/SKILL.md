---
name: document-progress
description: Document progress on a GitHub Issue with a verified absolute link to a pushed .md file
triggers:
  - user
  - model
allowed-tools:
  - read
  - exec
---

# Document Progress

## Steps

1. Ensure the `.md` file exists, is committed, and **pushed** to the remote default branch.
2. One command checks the file on origin and comments the absolute URL. Do not call `gh api --jq` as well.

```powershell
python C:\Git\github-projects-workflow\scripts\ghp.py doc <num> <path>
```

If this errors — push first. The comment is not posted until the blob exists.
3. Update the Issue body checklist to match reality.
