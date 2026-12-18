import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "tests-lock.ps1"
REPO_ROOT = Path(__file__).resolve().parent.parent
POWERSHELL = shutil.which("powershell")

pytestmark = pytest.mark.skipif(os.name != "nt" or not POWERSHELL, reason="Windows PowerShell lock wrapper")


def lock_env(tmp_path):
    env = os.environ.copy()
    env["AGENT_TEST_LOCKDIR"] = str(tmp_path / "locks")
    return env


def lock_cmd(inner, who="pytest", extra=()):
    return [
        POWERSHELL,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT),
        "-Who",
        who,
        "-Project",
        "fixture",
        "-BeatSec",
        "0.2",
        "-PollSec",
        "1",
        "-CheckSec",
        "0.5",
        *map(str, extra),
        "--",
        *map(str, inner),
    ]


def run_lock(tmp_path, inner, who="pytest", extra=(), timeout=20):
    return subprocess.run(
        lock_cmd(inner, who=who, extra=extra),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=lock_env(tmp_path),
        timeout=timeout,
    )


def combined(proc):
    return proc.stdout + proc.stderr


def write_interval_script(tmp_path):
    script = tmp_path / "write_interval.py"
    script.write_text(
        "import sys, time\n"
        "start = time.time()\n"
        "with open(sys.argv[1], 'w') as f:\n"
        "    f.write(f'{start:.6f} ')\n"
        "time.sleep(float(sys.argv[2]))\n"
        "end = time.time()\n"
        "with open(sys.argv[1], 'a') as f:\n"
        "    f.write(f'{end:.6f}')\n",
        encoding="ascii",
    )
    return script


def read_interval(path):
    start, end = path.read_text(encoding="ascii").split()
    return float(start), float(end)


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1]


def test_lock_root_proof(tmp_path):
    r = run_lock(tmp_path, [sys.executable, "-c", "print('lock-ok')"], who="root-proof")
    out = combined(r)
    assert r.returncode == 0, out
    assert "lock-ok" in r.stdout
    line = next(x for x in out.splitlines() if "LOCKROOT=" in x)
    root = Path(line.split("LOCKROOT=", 1)[1].strip())
    expected = (tmp_path / "locks" / "fixture").resolve()
    assert root == expected
    assert REPO_ROOT not in root.parents and root != REPO_ROOT


def test_exit_code_contract_core_cases(tmp_path):
    inner = run_lock(tmp_path, [sys.executable, "-c", "import sys; sys.exit(7)"], who="exit-inner")
    assert inner.returncode == 7, combined(inner)

    missing = run_lock(tmp_path, ["definitely-not-a-real-command-xyz"], who="exit-missing")
    assert missing.returncode == 127, combined(missing)

    bad = subprocess.run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), "-Who", "bad-params"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=lock_env(tmp_path),
        timeout=10,
    )
    assert bad.returncode == 2, combined(bad)


def test_repo_lock_root_rejected(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    env = lock_env(tmp_path)
    env["AGENT_TEST_LOCKDIR"] = str(repo / "locks")
    r = subprocess.run(
        lock_cmd([sys.executable, "-c", "print('must-not-run')"], who="repo-root"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=10,
    )
    out = combined(r)
    assert r.returncode == 2, out
    assert "inside a git repository" in out
    assert "must-not-run" not in r.stdout
    assert not (repo / "locks" / "fixture").exists()


def test_bare_repo_lock_root_rejected(tmp_path):
    bare = tmp_path / "repo.git"
    subprocess.run(["git", "init", "--bare", str(bare)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    env = lock_env(tmp_path)
    env["AGENT_TEST_LOCKDIR"] = str(bare / "locks")
    r = subprocess.run(
        lock_cmd([sys.executable, "-c", "print('must-not-run')"], who="bare-root"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=10,
    )
    out = combined(r)
    assert r.returncode == 2, out
    assert "inside a git repository" in out
    assert "must-not-run" not in r.stdout
    assert not (bare / "locks" / "fixture").exists()


def test_bare_repo_lock_root_rejected_without_git_on_path(tmp_path):
    bare = tmp_path / "repo.git"
    subprocess.run(["git", "init", "--bare", str(bare)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    env = lock_env(tmp_path)
    env["AGENT_TEST_LOCKDIR"] = str(bare / "locks")
    env["PATH"] = str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32")
    r = subprocess.run(
        lock_cmd([sys.executable, "-c", "print('must-not-run')"], who="bare-root-no-git"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=10,
    )
    out = combined(r)
    assert r.returncode == 2, out
    assert "inside a git repository" in out
    assert "must-not-run" not in r.stdout
    assert not (bare / "locks" / "fixture").exists()


def test_junction_lock_root_rejected(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    junction = outside / "link"
    mk = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(junction), str(repo)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if mk.returncode != 0:
        pytest.skip(f"cannot create junction: {mk.stdout}{mk.stderr}")
    env = lock_env(tmp_path)
    env["AGENT_TEST_LOCKDIR"] = str(junction / "locks")
    r = subprocess.run(
        lock_cmd([sys.executable, "-c", "print('must-not-run')"], who="junction-root"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=10,
    )
    out = combined(r)
    assert r.returncode == 2, out
    assert "inside a git repository" in out
    assert "must-not-run" not in r.stdout
    assert not (repo / "locks" / "fixture").exists()


def test_project_dot_names_rejected(tmp_path):
    for project in (".", "..", "...", "foo."):
        r = run_lock(
            tmp_path,
            [sys.executable, "-c", "print('must-not-run')"],
            who=f"project-{len(project)}",
            extra=("-Project", project),
        )
        out = combined(r)
        assert r.returncode == 2, out
        assert "bad project name" in out
        assert "must-not-run" not in r.stdout


def test_lock_loss_nonzero_inner_returns_75(tmp_path):
    inner = [sys.executable, "-c", "import sys, time; time.sleep(0.8); sys.exit(7)"]
    proc = subprocess.Popen(
        lock_cmd(inner, who="lock-loss"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=lock_env(tmp_path),
    )
    lock = tmp_path / "locks" / "fixture" / "tests.lock"
    deadline = time.time() + 5
    while time.time() < deadline and not (lock / "owner.txt").exists():
        time.sleep(0.05)
    assert (lock / "owner.txt").exists(), "wrapper did not acquire lock"
    shutil.rmtree(lock)
    stdout, stderr = proc.communicate(timeout=10)
    out = stdout + stderr
    assert proc.returncode == 75, out
    assert "lock was taken away" in out


def test_concurrent_acquisition(tmp_path):
    script = write_interval_script(tmp_path)
    files = [tmp_path / "one.txt", tmp_path / "two.txt"]
    cmds = [
        lock_cmd([sys.executable, script, files[0], "1.0"], who="concurrent-1"),
        lock_cmd([sys.executable, script, files[1], "1.0"], who="concurrent-2"),
    ]
    procs = [
        subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=lock_env(tmp_path))
        for cmd in cmds
    ]
    results = [p.communicate(timeout=15) for p in procs]
    assert all(p.returncode == 0 for p in procs), results
    intervals = [read_interval(p) for p in files]
    assert not overlaps(*intervals), intervals


def test_stale_lock_recovery(tmp_path):
    lock = tmp_path / "locks" / "fixture" / "tests.lock"
    lock.mkdir(parents=True)
    (lock / "owner.txt").write_text(
        "stale-owner 2000-01-01 00:00:00\r\n"
        "who=stale-owner\r\n"
        "host=fixture\r\n"
        "pid=999999\r\n"
        "token=stale\r\n"
        "started=2000-01-01T00:00:00.000Z\r\n"
        "cmd=python stale.py\r\n"
        "beat=2000-01-01T00:00:00.000Z\r\n"
        "beats=1\r\n",
        encoding="ascii",
    )
    r = run_lock(
        tmp_path,
        [sys.executable, "-c", "print('stale-ok')"],
        who="stale-test",
        extra=("-StaleMin", "0.02"),
    )
    out = combined(r)
    assert r.returncode == 0, out
    assert "stale-ok" in r.stdout
    assert not lock.exists()


def test_timeout_releases_lock(tmp_path):
    r = run_lock(
        tmp_path,
        [sys.executable, "-c", "import time; time.sleep(60)"],
        who="timeout-test",
        extra=("-MaxMin", "0.02"),
        timeout=15,
    )
    out = combined(r)
    assert r.returncode == 124, out
    assert "time limit" in out
    assert not (tmp_path / "locks" / "fixture" / "tests.lock").exists()


def msys_path(path):
    text = str(path).replace("\\", "/")
    return "/" + text[0].lower() + text[2:]


def git_bash():
    r"""Resolve Git Bash, not any bash.

    `bash` on PATH is often the WSL stub
    (``%LOCALAPPDATA%\\Microsoft\\WindowsApps\\bash.exe``), which has no
    `powershell` and cannot run this test's command. Returns
    ``(path_or_None, seen_paths)`` so the skip message can name what was
    found instead.
    """
    seen = []
    for cand in (
        shutil.which("bash"),
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files (x86)\Git\bin\bash.exe",
    ):
        if not cand or cand in seen or not os.path.exists(cand):
            continue
        seen.append(cand)
        try:
            probe = subprocess.run(
                [cand, "-c", "uname -s"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if probe.returncode == 0 and re.match(r"(MSYS|MINGW)", probe.stdout.strip()):
            return cand, seen
    return None, seen


def test_git_bash_invocation(tmp_path):
    bash, seen = git_bash()
    if not bash:
        pytest.skip(
            "Git Bash not found (needs MSYS/MINGW); existing bash: "
            + (", ".join(seen) if seen else "none")
        )
    command = (
        "powershell -NoProfile -ExecutionPolicy Bypass "
        f"-File {msys_path(SCRIPT)} -Who bash-test -Project fixture -- cmd //c \"echo bash-ok\""
    )
    r = subprocess.run(
        [bash, "-lc", command],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=lock_env(tmp_path),
        timeout=15,
    )
    out = combined(r)
    assert r.returncode == 0, out
    assert "bash-ok" in r.stdout


def test_interrupt_recovery(tmp_path):
    sleeper = [sys.executable, "-c", "import time; time.sleep(60)"]
    first = subprocess.Popen(
        lock_cmd(sleeper, who="interrupt-victim", extra=("-StaleMin", "0.02")),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=lock_env(tmp_path),
    )
    lock = tmp_path / "locks" / "fixture" / "tests.lock"
    deadline = time.time() + 5
    while time.time() < deadline and not (lock / "owner.txt").exists():
        time.sleep(0.1)
    assert (lock / "owner.txt").exists(), "first wrapper did not acquire lock"
    first.terminate()
    first.wait(timeout=5)

    second = run_lock(
        tmp_path,
        [sys.executable, "-c", "print('interrupt-ok')"],
        who="interrupt-recovery",
        extra=("-StaleMin", "0.02"),
        timeout=15,
    )
    out = combined(second)
    assert second.returncode == 0, out
    assert "interrupt-ok" in second.stdout


def test_slots_two(tmp_path):
    script = write_interval_script(tmp_path)
    files = [tmp_path / "slot-a.txt", tmp_path / "slot-b.txt", tmp_path / "slot-c.txt"]
    procs = []
    for i, path in enumerate(files, 1):
        procs.append(
            subprocess.Popen(
                lock_cmd([sys.executable, script, path, "1.0"], who=f"slots-{i}", extra=("-Slots", "2")),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=lock_env(tmp_path),
            )
        )
    results = [p.communicate(timeout=20) for p in procs]
    assert all(p.returncode == 0 for p in procs), results
    intervals = sorted((read_interval(p) for p in files), key=lambda x: x[0])
    assert overlaps(intervals[0], intervals[1]), intervals
    assert intervals[2][0] >= min(intervals[0][1], intervals[1][1]) - 0.2, intervals
