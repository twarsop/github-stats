from datetime import datetime
import json

import pytest
import requests

import github_repository
from github_repository import *

API = "https://api.github.com"
NOW = 1_000_000

def make_response(body, status_code=200, headers=None, next_url=None):
    response = requests.Response()
    response.status_code = status_code
    response._content = json.dumps(body).encode()
    response.headers.update(headers or {})
    if next_url:
        response.headers["link"] = f'<{next_url}>; rel="next"'
    return response

def make_commit(sha, date="2020-06-01T12:00:00Z", login="me", email="me@example.com", parents=1):
    return {
        "sha": sha,
        "commit": {"author": {"date": date, "name": "Name", "email": email}},
        "author": {"login": login} if login else None,
        "parents": [{}] * parents,
    }

@pytest.fixture(autouse=True)
def cache_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(github_repository, "CACHE_DIR", tmp_path)
    return tmp_path

@pytest.fixture
def sleeps(monkeypatch):
    sleeps = []
    monkeypatch.setattr(github_repository.time, "sleep", sleeps.append)
    monkeypatch.setattr(github_repository.time, "time", lambda: NOW)
    return sleeps

@pytest.fixture
def github(monkeypatch, sleeps):
    """Maps urls to the responses to return, in order. Requests made are recorded in `calls`."""
    class FakeGitHub:
        def __init__(self):
            self.responses = {}
            self.calls = []

        def get(self, url, headers=None, params=None, timeout=None):
            self.calls.append((url, params))
            return self.responses[url].pop(0)

    fake = FakeGitHub()
    monkeypatch.setattr(github_repository.requests, "get", fake.get)
    return fake

def test_get_commit_filenames_follows_every_page(github):
    github.responses = {
        f"{API}/search/repositories": [make_response({"items": [{"name": "a"}]}, next_url=f"{API}/repos-page-2")],
        f"{API}/repos-page-2": [make_response({"items": [{"name": "b"}]})],
        f"{API}/repos/me/a/commits": [make_response([make_commit("a1")], next_url=f"{API}/commits-page-2")],
        f"{API}/commits-page-2": [make_response([make_commit("a2")])],
        f"{API}/repos/me/b/commits": [make_response([make_commit("b1")])],
        f"{API}/repos/me/a/commits/a1": [make_response({"files": [{"filename": "1.py", "additions": 1}]}, next_url=f"{API}/files-page-2")],
        f"{API}/files-page-2": [make_response({"files": [{"filename": "2.py", "additions": 2}]})],
        f"{API}/repos/me/a/commits/a2": [make_response({"files": [{"filename": "3.py", "additions": 3}]})],
        f"{API}/repos/me/b/commits/b1": [make_response({"files": [{"filename": "4.py", "additions": 4}]})],
    }

    commit_filenames = get_commit_filenames("me", "2020-01-01", "2020-12-31")

    date = datetime(2020, 6, 1, 12)
    assert commit_filenames == [CommitFilename(date, f"{i}.py", i, "b" if i == 4 else "a") for i in range(1, 5)]

def get_counted_shas(github, commits, additional_authors=()):
    github.responses = {
        f"{API}/search/repositories": [make_response({"items": [{"name": "a"}]})],
        f"{API}/repos/me/a/commits": [make_response(commits)],
        **{f"{API}/repos/me/a/commits/{c['sha']}": [make_response({"files": [{"filename": c["sha"], "additions": 1}]})] for c in commits},
    }
    return [c.filename for c in get_commit_filenames("me", "2020-01-01", "2020-12-31", additional_authors)]

def test_get_commit_filenames_only_counts_user_and_additional_authors(github, capsys):
    commits = [
        make_commit("mine", login="Me"),
        make_commit("by-login", login="claude", email="x@example.com"),
        make_commit("by-email", login=None, email="Agent@localhost"),
        make_commit("other", login="someone", email="someone@example.com"),
        make_commit("unlinked", login=None, email="unknown@example.com"),
    ]

    assert get_counted_shas(github, commits, ["claude", "agent@localhost"]) == ["mine", "by-login", "by-email"]
    assert "Skipped 1 commit(s) by Name <someone@example.com>" in capsys.readouterr().err

def test_get_commit_filenames_without_additional_authors_only_counts_user(github):
    assert get_counted_shas(github, [make_commit("mine"), make_commit("other", login="claude")]) == ["mine"]

def test_get_commit_filenames_ignores_merges_but_not_first_commit(github):
    assert get_counted_shas(github, [make_commit("merge", parents=2), make_commit("first", parents=0)]) == ["first"]

def test_get_commits_requests_full_pages_and_includes_whole_of_until_date(github):
    url = f"{API}/repos/me/a/commits"
    github.responses = {url: [make_response([])]}

    get_commits("me", "a", "2020-01-01", "2020-12-31")

    assert github.calls == [(url, {"since": "2020-01-01", "until": "2020-12-31T23:59:59Z", "per_page": 100})]

def test_to_end_of_day_leaves_explicit_time_unchanged():
    assert to_end_of_day("2020-12-31T10:00:00Z") == "2020-12-31T10:00:00Z"

def test_get_commits_empty_repo_returns_empty(github):
    github.responses = {f"{API}/repos/me/a/commits": [make_response({"message": "Git Repository is empty."}, 409)]}

    assert get_commits("me", "a", "2020-01-01", "2020-12-31") == []

def test_get_commits_repo_token_cannot_access_warns_and_returns_empty(github, capsys):
    github.responses = {f"{API}/repos/me/a/commits": [make_response({"message": "Resource not accessible by personal access token"}, 403)]}

    assert get_commits("me", "a", "2020-01-01", "2020-12-31") == []
    assert "skipping a" in capsys.readouterr().err

def test_get_commits_other_failure_raises(github):
    github.responses = {f"{API}/repos/me/a/commits": [make_response({"message": "Bad credentials"}, 401)]}

    with pytest.raises(GitHubApiError):
        get_commits("me", "a", "2020-01-01", "2020-12-31")

def test_get_commit_files_only_fetches_a_commit_once(github):
    github.responses = {f"{API}/repos/me/a/commits/a1": [make_response({"files": [{"filename": "1.py", "additions": 1, "patch": "+x"}]})]}

    first = get_commit_files("me", "a", "a1")
    second = get_commit_files("me", "a", "a1")

    assert first == second == [{"filename": "1.py", "additions": 1}]
    assert len(github.calls) == 1

def test_get_commit_files_does_not_cache_failures(github, cache_dir):
    github.responses = {f"{API}/repos/me/a/commits/a1": [make_response({"message": "Not Found"}, 404)]}

    with pytest.raises(GitHubApiError):
        get_commit_files("me", "a", "a1")

    assert list(cache_dir.rglob("*.*")) == []

@pytest.mark.parametrize("status_code, headers, message, expected_wait", [
    (403, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": str(NOW + 120)}, "API rate limit exceeded", 121),
    (403, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": str(NOW - 5)}, "API rate limit exceeded", 1),
    (429, {"retry-after": "7"}, "Slow down", 7),
    (403, {}, "You have exceeded a secondary rate limit", 60),
    (502, {}, "Bad gateway", 2),
])
def test_temporary_failure_waits_then_retries(github, sleeps, status_code, headers, message, expected_wait):
    url = f"{API}/x"
    github.responses = {url: [make_response({"message": message}, status_code, headers), make_response("ok")]}

    assert get_github_response(url).json() == "ok"
    assert sleeps == [expected_wait]

@pytest.mark.parametrize("status_code", [401, 403, 404])
def test_permanent_failure_raises_without_retrying(github, sleeps, status_code):
    url = f"{API}/x"
    github.responses = {url: [make_response({"message": "Nope"}, status_code, {"x-ratelimit-remaining": "42"})]}

    with pytest.raises(GitHubApiError) as error:
        get_github_response(url)

    assert error.value.status_code == status_code
    assert sleeps == []

def test_gives_up_after_max_attempts(github):
    url = f"{API}/x"
    github.responses = {url: [make_response({}, 500) for _ in range(MAX_ATTEMPTS)]}

    with pytest.raises(GitHubApiError):
        get_github_response(url)

    assert len(github.calls) == MAX_ATTEMPTS
