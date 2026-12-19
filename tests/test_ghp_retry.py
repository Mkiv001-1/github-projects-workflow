"""Tests for ghp.gh retry/backoff on GitHub rate limits.

A secondary rate limit asks for a pause, so the call is retried with
growing backoff (or the Retry-After hint). A primary limit needs the
hourly reset; retrying it would only hide the problem.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import ghp


@pytest.fixture(autouse=True)
def no_jitter(monkeypatch):
    """Backoff assertions compare exact sleeps; jitter has its own test."""
    monkeypatch.setattr(ghp, "_jitter", lambda: 0)


def ok(cmd=("gh",)):
    return subprocess.CompletedProcess(list(cmd), 0, stdout="{}", stderr="")


def fail(stderr, code=1):
    return subprocess.CompletedProcess(["gh"], code, stdout="", stderr=stderr)


def test_secondary_limit_retries_then_succeeds(monkeypatch):
    calls = []
    results = [fail("You have exceeded a secondary rate limit"), ok()]

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return results[len(calls) - 1]

    sleeps = []
    monkeypatch.setattr(ghp.subprocess, "run", fake_run)
    monkeypatch.setattr(ghp.time, "sleep", sleeps.append)
    r = ghp.gh("project", "item-list")
    assert r.returncode == 0
    assert len(calls) == 2
    assert sleeps == [5]


def test_backoff_grows(monkeypatch):
    results = [fail("secondary rate limit"),
               fail("secondary rate limit"),
               ok()]
    monkeypatch.setattr(ghp.subprocess, "run",
                        lambda cmd, **kwargs: results.pop(0))
    sleeps = []
    monkeypatch.setattr(ghp.time, "sleep", sleeps.append)
    ghp.gh("project", "item-list")
    assert sleeps == [5, 10]


def test_retry_after_is_honored(monkeypatch):
    results = [fail("secondary rate limit. Retry-After: 30"), ok()]
    monkeypatch.setattr(ghp.subprocess, "run",
                        lambda cmd, **kwargs: results.pop(0))
    sleeps = []
    monkeypatch.setattr(ghp.time, "sleep", sleeps.append)
    ghp.gh("project", "item-list")
    assert sleeps == [30]


def test_plain_error_does_not_retry(monkeypatch):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return fail("HTTP 404: Not Found")

    monkeypatch.setattr(ghp.subprocess, "run", fake_run)
    with pytest.raises(SystemExit):
        ghp.gh("issue", "view", "999")
    assert len(calls) == 1


def test_attempts_exhausted_raises(monkeypatch):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return fail("secondary rate limit")

    monkeypatch.setattr(ghp.subprocess, "run", fake_run)
    monkeypatch.setattr(ghp.time, "sleep", lambda s: None)
    with pytest.raises(SystemExit):
        ghp.gh("project", "item-list", attempts=3)
    assert len(calls) == 3


def test_primary_limit_fails_without_retry(monkeypatch):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[:2] == ["gh", "api"] and "rate_limit" in cmd:
            return subprocess.CompletedProcess(
                cmd, 0, stdout='{"resources":{"graphql":{"reset":1797670283}}}',
                stderr="")
        return fail("API rate limit already exceeded for user ID 1")

    monkeypatch.setattr(ghp.subprocess, "run", fake_run)
    monkeypatch.setattr(ghp.time, "time", lambda: 1000)
    with pytest.raises(SystemExit):
        ghp.gh("api", "graphql", "-f", "query=x")
    # one failing query + one rate_limit hint; no retry of the query
    assert len(calls) == 2


def test_debug_rate_limit_prints_only_with_env(monkeypatch, capsys):
    data = {"data": {"rateLimit": {"cost": 3, "remaining": 10,
                                   "resetAt": "2026-12-19T09:00:00Z"}}}
    monkeypatch.delenv("GHP_DEBUG", raising=False)
    ghp.debug_rate_limit(data)
    assert capsys.readouterr().err == ""
    monkeypatch.setenv("GHP_DEBUG", "1")
    ghp.debug_rate_limit(data)
    err = capsys.readouterr().err
    assert "cost=3" in err
    assert "remaining=10" in err


def test_debug_rate_limit_survives_missing_payload(monkeypatch, capsys):
    monkeypatch.setenv("GHP_DEBUG", "1")
    ghp.debug_rate_limit({})
    ghp.debug_rate_limit(None)
    assert capsys.readouterr().err == ""


def test_gateway_5xx_retries(monkeypatch):
    results = [fail("HTTP 502: Bad Gateway"), ok()]
    monkeypatch.setattr(ghp.subprocess, "run", lambda cmd, **k: results.pop(0))
    sleeps = []
    monkeypatch.setattr(ghp.time, "sleep", sleeps.append)
    assert ghp.gh("project", "item-list").returncode == 0
    assert sleeps == [5]


def test_network_error_retries(monkeypatch):
    results = [fail("Could not resolve host: api.github.com"), ok()]
    monkeypatch.setattr(ghp.subprocess, "run", lambda cmd, **k: results.pop(0))
    monkeypatch.setattr(ghp.time, "sleep", lambda s: None)
    assert ghp.gh("project", "item-list").returncode == 0


def test_jitter_is_added_to_the_pause(monkeypatch):
    monkeypatch.setattr(ghp, "_jitter", lambda: 0.5)
    results = [fail("secondary rate limit"), ok()]
    monkeypatch.setattr(ghp.subprocess, "run", lambda cmd, **k: results.pop(0))
    sleeps = []
    monkeypatch.setattr(ghp.time, "sleep", sleeps.append)
    ghp.gh("project", "item-list")
    assert sleeps == [5.5]


def test_primary_limit_waits_for_near_reset(monkeypatch):
    results = [fail("API rate limit already exceeded for user ID 1"), ok()]

    def fake_run(cmd, **kwargs):
        if cmd[:2] == ["gh", "api"] and "rate_limit" in cmd:
            return subprocess.CompletedProcess(
                cmd, 0,
                stdout=json.dumps({"resources": {"graphql": {"reset": 1010}}}),
                stderr="")
        return results.pop(0)

    monkeypatch.setattr(ghp.subprocess, "run", fake_run)
    monkeypatch.setattr(ghp.time, "time", lambda: 1000)
    sleeps = []
    monkeypatch.setattr(ghp.time, "sleep", sleeps.append)
    assert ghp.gh("api", "graphql", "-f", "query=x").returncode == 0
    assert sleeps == [12]
