import hashlib
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "review_fingerprint.py"


def run_fp(*args, cwd=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
    )


def sha(data):
    return hashlib.sha256(data).hexdigest()


def make_repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    return root


def test_required_files_sorted_repo_relative_posix(tmp_path):
    root = make_repo(tmp_path)
    (root / "b.txt").write_bytes(b"bravo")
    (root / "a").mkdir()
    (root / "a" / "z.txt").write_bytes(b"zulu")

    r = run_fp("--repo", root, "--file", "b.txt", "--file", "a/z.txt")

    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        "INPUT FINGERPRINTS:",
        f"sha256       {sha(b'zulu')}  a/z.txt",
        f"sha256       {sha(b'bravo')}  b.txt",
    ]


def test_optional_and_not_required_absent_states(tmp_path):
    root = make_repo(tmp_path)
    r = run_fp(
        "--repo", root,
        "--optional", "audits/missing.md",
        "--not-required", "audits/not-needed.md",
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        "INPUT FINGERPRINTS:",
        "ABSENT       audits/missing.md",
        "NOT_REQUIRED audits/not-needed.md",
    ]


def test_not_required_existing_file_is_hashed(tmp_path):
    root = make_repo(tmp_path)
    (root / "audit.md").write_bytes(b"audit")
    r = run_fp("--repo", root, "--not-required", "audit.md")
    assert r.returncode == 0, r.stderr
    assert f"sha256       {sha(b'audit')}  audit.md" in r.stdout
    assert "NOT_REQUIRED" not in r.stdout


def test_missing_required_file_is_error(tmp_path):
    root = make_repo(tmp_path)
    r = run_fp("--repo", root, "--file", "missing.md")
    assert r.returncode == 2
    assert "missing required file: missing.md" in r.stderr


def test_duplicate_input_is_error(tmp_path):
    root = make_repo(tmp_path)
    (root / "x.md").write_bytes(b"x")
    r = run_fp("--repo", root, "--file", "x.md", "--optional", "x.md")
    assert r.returncode == 2
    assert "duplicate input path x.md" in r.stderr


def test_path_escaping_repo_is_error(tmp_path):
    root = make_repo(tmp_path)
    r = run_fp("--repo", root, "--file", "../outside.md")
    assert r.returncode == 2
    assert "path escapes repo root" in r.stderr


def test_existing_directory_is_not_conditional_absence(tmp_path):
    root = make_repo(tmp_path)
    (root / "docs").mkdir()
    for flag in ("--file", "--optional", "--not-required"):
        r = run_fp("--repo", root, flag, "docs")
        assert r.returncode == 2
        assert "input path is not a regular file: docs" in r.stderr


def test_sentinel_ordering_is_fixed(tmp_path):
    root = make_repo(tmp_path)
    r = run_fp(
        "--repo", root,
        "--glossary-none", "--references-none", "--previous-review-none",
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        "INPUT FINGERPRINTS:",
        "PREVIOUS_REVIEW_NONE",
        "REFERENCES_NONE",
        "GLOSSARY_NONE",
    ]


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def git_out(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True).stdout.strip()


def init_git_repo_with_review(root):
    git(root, "init")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "review.md").write_bytes(b"pass one\n")
    git(root, "add", "review.md")
    git(root, "commit", "-m", "pass one")
    return git_out(root, "rev-parse", "HEAD")


def test_previous_review_hashes_bytes_at_recorded_commit(tmp_path):
    root = make_repo(tmp_path)
    git(root, "init")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    review = root / "review.md"
    review.write_bytes(b"pass one\n")
    git(root, "add", "review.md")
    git(root, "commit", "-m", "pass one")
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True,
        stdout=subprocess.PIPE, text=True,
    ).stdout.strip()
    review.write_bytes(b"pass one\npass two draft\n")

    r = run_fp("--repo", root, "--previous-review", "review.md", commit)

    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        "INPUT FINGERPRINTS:",
        f"PREVIOUS_REVIEW commit={commit} sha256={sha(b'pass one\n')}",
    ]


def test_previous_review_rejects_mutable_or_short_revision(tmp_path):
    root = make_repo(tmp_path)
    git(root, "init")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "review.md").write_bytes(b"pass one\n")
    git(root, "add", "review.md")
    git(root, "commit", "-m", "pass one")
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True,
        stdout=subprocess.PIPE, text=True,
    ).stdout.strip()

    for rev in ("HEAD", "main", commit[:12], commit.upper()):
        r = run_fp("--repo", root, "--previous-review", "review.md", rev)
        assert r.returncode == 2
        assert "full lowercase 40/64-char hex SHA" in r.stderr


def test_previous_review_rejects_noncommit_object_ids(tmp_path):
    root = make_repo(tmp_path)
    commit = init_git_repo_with_review(root)
    tree = git_out(root, "rev-parse", "HEAD^{tree}")
    blob = git_out(root, "rev-parse", "HEAD:review.md")
    git(root, "tag", "-a", "v1", "-m", "tag")
    tag = git_out(root, "rev-parse", "v1")
    missing = "0" * len(commit)

    for object_id in (tree, blob, tag, missing):
        r = run_fp("--repo", root, "--previous-review", "review.md", object_id)
        assert r.returncode == 2
        assert "commit" in r.stderr


def test_previous_review_rejects_directory_at_commit(tmp_path):
    root = make_repo(tmp_path)
    init_git_repo_with_review(root)
    (root / "docs").mkdir()
    (root / "docs" / "x.md").write_bytes(b"x")
    git(root, "add", "docs/x.md")
    git(root, "commit", "-m", "add docs")
    commit = git_out(root, "rev-parse", "HEAD")

    r = run_fp("--repo", root, "--previous-review", "docs", commit)

    assert r.returncode == 2
    assert "not a regular file blob" in r.stderr


def test_previous_review_rejects_symlink_and_submodule_modes(tmp_path):
    root = make_repo(tmp_path)
    commit = init_git_repo_with_review(root)
    blob = git_out(root, "rev-parse", "HEAD:review.md")
    git(root, "update-index", "--add", "--cacheinfo", f"120000,{blob},link.md")
    git(root, "commit", "-m", "add symlink entry")
    symlink_commit = git_out(root, "rev-parse", "HEAD")

    r = run_fp("--repo", root, "--previous-review", "link.md", symlink_commit)
    assert r.returncode == 2
    assert "not a regular file blob" in r.stderr

    git(root, "update-index", "--add", "--cacheinfo", f"160000,{commit},submodule")
    git(root, "commit", "-m", "add submodule entry")
    submodule_commit = git_out(root, "rev-parse", "HEAD")

    r = run_fp("--repo", root, "--previous-review", "submodule", submodule_commit)
    assert r.returncode == 2
    assert "not a regular file blob" in r.stderr


def test_non_ascii_path_output_is_utf8(tmp_path):
    root = make_repo(tmp_path)
    target = root / "глава.md"
    data = "привет\n".encode("utf-8")
    target.write_bytes(data)
    raw = subprocess.run(
        [sys.executable, str(SCRIPT), "--repo", str(root), "--file", "глава.md"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    assert raw.returncode == 0, raw.stderr.decode("utf-8", "replace")
    expected = f"sha256       {sha(data)}  глава.md\n".encode("utf-8")
    assert expected in raw.stdout


def test_wsl_mnt_repo_root_spelling_normalizes_on_windows(tmp_path):
    if os.name != "nt":
        return
    root = make_repo(tmp_path)
    (root / "x.md").write_bytes(b"x")
    win = str(root).replace("\\", "/")
    mnt = "/mnt/" + win[0].lower() + win[2:]
    r = run_fp("--repo", mnt, "--file", "x.md")
    assert r.returncode == 0, r.stderr
    assert f"sha256       {sha(b'x')}  x.md" in r.stdout


def test_absolute_windows_path_normalizes_to_repo_relative(tmp_path):
    if os.name != "nt":
        return
    root = make_repo(tmp_path)
    target = root / "x.md"
    target.write_bytes(b"x")
    r = run_fp("--repo", root, "--file", str(target))
    assert r.returncode == 0, r.stderr
    assert f"sha256       {sha(b'x')}  x.md" in r.stdout


def test_wsl_mnt_windows_path_spelling_normalizes_on_windows(tmp_path):
    if os.name != "nt":
        return
    root = make_repo(tmp_path)
    target = root / "x.md"
    target.write_bytes(b"x")
    win = str(target).replace("\\", "/")
    drive = win[0].lower()
    mnt = "/mnt/" + drive + win[2:]
    r = run_fp("--repo", root, "--file", mnt)
    assert r.returncode == 0, r.stderr
    assert f"sha256       {sha(b'x')}  x.md" in r.stdout


def test_no_inputs_is_error(tmp_path):
    root = make_repo(tmp_path)
    r = run_fp("--repo", root)
    assert r.returncode == 2
    assert "no inputs specified" in r.stderr
