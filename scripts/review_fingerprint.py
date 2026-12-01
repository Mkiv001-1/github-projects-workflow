#!/usr/bin/env python3
"""Deterministic input fingerprint manifest for evidence-bound reviews."""
import argparse
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

SENTINEL_ORDER = {
    "PREVIOUS_REVIEW": 0,
    "PREVIOUS_REVIEW_NONE": 0,
    "REFERENCES_NONE": 1,
    "GLOSSARY_NONE": 2,
}

FULL_SHA_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


def _translate_mnt_path(raw):
    if os.name == "nt" and len(raw) > 7 and raw.startswith("/mnt/") and raw[5].isalpha() and raw[6] == "/":
        return raw[5].upper() + ":/" + raw[7:]
    return raw


def repo_root(path):
    raw = _translate_mnt_path(str(path))
    root = Path(raw).resolve()
    if not root.is_dir():
        raise ValueError(f"repo root is not a directory: {path}")
    return root


def normalize_repo_path(root, raw):
    raw = _translate_mnt_path(str(raw))
    p = Path(raw)
    if not p.is_absolute():
        p = root / p
    resolved = p.resolve(strict=False)
    try:
        rel = resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"path escapes repo root: {raw}") from exc
    rel_s = rel.as_posix()
    if rel_s in ("", "."):
        raise ValueError(f"path must name a file, not repo root: {raw}")
    return resolved, rel_s


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def hash_file(path):
    return sha256_bytes(path.read_bytes())


def git_run(root, *args):
    return subprocess.run(
        ["git", *args],
        cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )


def git_error(prefix, result):
    detail = result.stderr.decode("utf-8", "replace").strip()
    return ValueError(f"{prefix}: {detail}")


def validate_commit_sha(root, commit):
    r = git_run(root, "rev-parse", "--verify", f"{commit}^{{commit}}")
    if r.returncode != 0:
        raise git_error(f"not a commit object: {commit}", r)
    resolved = r.stdout.decode("ascii", "replace").strip()
    if resolved != commit:
        raise ValueError(f"object is not itself a commit SHA: {commit} resolves to {resolved}")
    return commit


def git_regular_blob_bytes(root, commit, rel_path):
    r = git_run(root, "ls-tree", "-z", commit, "--", rel_path)
    if r.returncode != 0:
        raise git_error(f"git ls-tree failed for {commit}:{rel_path}", r)
    record = r.stdout.split(b"\0", 1)[0]
    if not record:
        raise ValueError(f"path missing at commit: {rel_path}")
    try:
        meta, encoded_path = record.split(b"\t", 1)
        mode, obj_type, object_id = meta.decode("ascii").split()
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot parse git ls-tree record for {rel_path}") from exc
    if encoded_path != rel_path.encode("utf-8"):
        raise ValueError(f"git ls-tree path mismatch for {rel_path}")
    if obj_type != "blob" or mode not in {"100644", "100755"}:
        raise ValueError(f"path at commit is not a regular file blob: {rel_path}")
    blob = git_run(root, "cat-file", "blob", object_id)
    if blob.returncode != 0:
        raise git_error(f"git cat-file failed for {rel_path}", blob)
    return blob.stdout


def collect(args):
    root = repo_root(args.repo)
    entries = []
    errors = []
    seen = {}

    def remember(rel, kind):
        if rel in seen:
            errors.append(f"duplicate input path {rel} as {seen[rel]} and {kind}")
        seen[rel] = kind

    def file_entry(raw, kind):
        try:
            path, rel = normalize_repo_path(root, raw)
            remember(rel, kind)
            exists = path.exists() or path.is_symlink()
            if exists and not path.is_file():
                errors.append(f"input path is not a regular file: {rel}")
                return
            if kind == "required" and not exists:
                errors.append(f"missing required file: {rel}")
                return
            if exists:
                entries.append(("file", rel, hash_file(path)))
            elif kind == "optional":
                entries.append(("absent", rel, None))
            elif kind == "not-required":
                entries.append(("not-required", rel, None))
        except (OSError, ValueError) as exc:
            errors.append(str(exc))

    for raw in args.file or []:
        file_entry(raw, "required")
    for raw in args.optional or []:
        file_entry(raw, "optional")
    for raw in args.not_required or []:
        file_entry(raw, "not-required")

    previous = None
    if args.previous_review and args.previous_review_none:
        errors.append("--previous-review and --previous-review-none are mutually exclusive")
    elif args.previous_review:
        raw_path, commit = args.previous_review
        try:
            if not FULL_SHA_RE.fullmatch(commit):
                raise ValueError(f"--previous-review commit must be a full lowercase 40/64-char hex SHA: {commit}")
            validate_commit_sha(root, commit)
            _, rel = normalize_repo_path(root, raw_path)
            data = git_regular_blob_bytes(root, commit, rel)
            previous = ("PREVIOUS_REVIEW", commit, sha256_bytes(data))
        except ValueError as exc:
            errors.append(str(exc))
    elif args.previous_review_none:
        previous = ("PREVIOUS_REVIEW_NONE", None, None)

    sentinels = []
    if previous:
        sentinels.append(previous)
    if args.references_none:
        sentinels.append(("REFERENCES_NONE", None, None))
    if args.glossary_none:
        sentinels.append(("GLOSSARY_NONE", None, None))

    return root, entries, sentinels, errors


def render(entries, sentinels):
    out = ["INPUT FINGERPRINTS:"]
    files = sorted((e for e in entries if e[0] == "file"), key=lambda e: e[1])
    states = sorted((e for e in entries if e[0] != "file"), key=lambda e: (e[1], e[0]))
    for _, rel, digest in files:
        out.append(f"sha256       {digest}  {rel}")
    for kind, rel, _ in states:
        label = "ABSENT" if kind == "absent" else "NOT_REQUIRED"
        out.append(f"{label:<13}{rel}")
    sentinels = sorted(sentinels, key=lambda s: SENTINEL_ORDER[s[0]])
    for kind, commit, digest in sentinels:
        if kind == "PREVIOUS_REVIEW":
            out.append(f"PREVIOUS_REVIEW commit={commit} sha256={digest}")
        else:
            out.append(kind)
    return "\n".join(out) + "\n"


def build_parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default=".", help="repository root (default: cwd)")
    p.add_argument("--file", action="append", help="required file input; missing file is an error")
    p.add_argument("--optional", action="append", help="conditional file input; missing file renders ABSENT")
    p.add_argument("--not-required", action="append", help="conditional non-required file; missing file renders NOT_REQUIRED, existing file is hashed")
    p.add_argument("--previous-review", nargs=2, metavar=("PATH", "COMMIT"), help="hash regular-file blob PATH as of immutable COMMIT")
    p.add_argument("--previous-review-none", action="store_true", help="record PREVIOUS_REVIEW_NONE")
    p.add_argument("--references-none", action="store_true", help="record REFERENCES_NONE")
    p.add_argument("--glossary-none", action="store_true", help="record GLOSSARY_NONE")
    return p


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        sys.stderr.reconfigure(encoding="utf-8", newline="\n")
    args = build_parser().parse_args(argv)
    try:
        _, entries, sentinels, errors = collect(args)
    except ValueError as exc:
        print(f"review_fingerprint: error: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(f"review_fingerprint: error: {error}", file=sys.stderr)
        return 2
    if not entries and not sentinels:
        print("review_fingerprint: error: no inputs specified", file=sys.stderr)
        return 2
    sys.stdout.write(render(entries, sentinels))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
