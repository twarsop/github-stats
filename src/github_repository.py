from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
from progress import Progress
from pydantic.dataclasses import dataclass
import requests
import time

HEADERS = None if "token" not in os.environ else {"Authorization": f"token {os.environ['token']}"}
GITHUB_API_BASE_URL = "https://api.github.com"
PAGE_SIZE = 100
MAX_ATTEMPTS = 5
REQUEST_TIMEOUT_SECONDS = 30
SECONDARY_RATE_LIMIT_WAIT_SECONDS = 60

# A commit's contents never change for a given sha, so they only ever need to be fetched once
CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache" / "commits"

class GitHubApiError(Exception):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code

@dataclass
class CommitFilename:
    datetime: datetime
    filename: str
    additions: int
    repository: str = ""

def get_commit_filenames(github_username, commits_since_date, commits_until_date, additional_authors=(), progress=None):
    progress = progress or Progress()
    try:
        commits = get_commits_to_count(github_username, commits_since_date, commits_until_date, additional_authors, progress)
        return get_filenames_for_commits(github_username, commits, progress)
    finally:
        progress.clear()

def get_commits_to_count(github_username, commits_since_date, commits_until_date, additional_authors, progress):
    """Returns a (repo name, commit) pair for each commit"""
    commits_to_count = []
    authors = {author.lower() for author in (github_username, *additional_authors)}
    skipped_authors = Counter()

    progress.update(0, 1, "Step 1/2: finding repos")
    repositories = get_repositories(github_username, progress)

    for index, repo in enumerate(repositories):
        progress.update(index, len(repositories), f"Step 1/2: listing commits, repo {index + 1}/{len(repositories)} ({repo['name']})")
        for commit in get_commits(github_username, repo["name"], commits_since_date, commits_until_date, progress):
            # A merge repeats the additions of the commits being merged, which are already counted individually
            if len(commit["parents"]) > 1:
                continue

            if not is_by_any_author(commit, authors):
                skipped_authors[f"{commit['commit']['author']['name']} <{commit['commit']['author']['email']}>"] += 1
                continue

            commits_to_count.append((repo["name"], commit))

    for author, count in skipped_authors.items():
        progress.log(f"Skipped {count} commit(s) by {author}, who isn't in additional_authors")

    return commits_to_count

def get_filenames_for_commits(github_username, commits, progress):
    commit_filenames = []

    for index, (repo_name, commit) in enumerate(commits):
        progress.update(index, len(commits), f"Step 2/2: reading commit {index + 1}/{len(commits)} ({repo_name})")
        commit_datetime = datetime.strptime(commit["commit"]["author"]["date"], '%Y-%m-%dT%H:%M:%SZ')
        for file in get_commit_files(github_username, repo_name, commit["sha"], progress):
            commit_filenames.append(CommitFilename(datetime=commit_datetime, filename=file["filename"], additions=file["additions"], repository=repo_name))

    return commit_filenames

def is_by_any_author(commit, authors):
    # The GitHub account is missing when the commit's email isn't linked to one
    login = (commit["author"] or {}).get("login", "")
    return login.lower() in authors or commit["commit"]["author"]["email"].lower() in authors

def get_repositories(github_username, progress=None):
    pages = get_github_pages("search/repositories", {"q": f"user:{github_username}", "per_page": PAGE_SIZE}, progress)
    return [repo for page in pages for repo in page["items"]]

def get_commits(github_username, repo_name, commits_since_date, commits_until_date, progress=None):
    params = {"since": commits_since_date, "until": to_end_of_day(commits_until_date), "per_page": PAGE_SIZE}
    try:
        pages = get_github_pages(f"repos/{github_username}/{repo_name}/commits", params, progress)
        return [commit for page in pages for commit in page]
    except GitHubApiError as error:
        # GitHub responds with a 409 when a repo has no commits at all
        if error.status_code == 409:
            return []
        # One repo the token hasn't been given access to shouldn't prevent stats for all of the others
        if error.status_code == 403 and "not accessible by" in str(error):
            (progress or Progress()).log(f"WARNING: skipping {repo_name}, its commits are missing from the stats because the token can't read it")
            return []
        raise

def get_commit_files(github_username, repo_name, sha, progress=None):
    cache_path = CACHE_DIR / github_username / repo_name / f"{sha}.json"
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))

    # Commits which change a lot of files have their files split over several pages
    pages = get_github_pages(f"repos/{github_username}/{repo_name}/commits/{sha}", progress=progress)
    files = [{"filename": file["filename"], "additions": file["additions"]} for page in pages for file in page["files"]]

    # Write then rename so that an interrupted run can't leave a half written file in the cache
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = cache_path.with_suffix(".tmp")
    temp_path.write_text(json.dumps(files), encoding="utf-8")
    temp_path.replace(cache_path)

    return files

def to_end_of_day(date):
    # GitHub treats a date without a time as midnight, which would exclude the commits made on that day
    return date if "T" in date else f"{date}T23:59:59Z"

def get_github_pages(endpoint, params=None, progress=None):
    url = f"{GITHUB_API_BASE_URL}/{endpoint}"
    while url:
        response = get_github_response(url, params, progress)
        yield response.json()
        # The url for the next page already includes the params
        url = response.links.get("next", {}).get("url")
        params = None

def get_github_response(url, params=None, progress=None):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        response = requests.get(url, headers=HEADERS, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        if response.status_code == 200:
            return response

        wait_seconds = get_retry_wait_seconds(response, attempt)
        if wait_seconds is None or attempt == MAX_ATTEMPTS:
            raise GitHubApiError(f"GitHub returned {response.status_code} for {url}: {response.text[:200]}", response.status_code)

        (progress or Progress()).log(f"GitHub returned {response.status_code} for {url}, retrying in {wait_seconds} seconds")
        time.sleep(wait_seconds)

def get_retry_wait_seconds(response, attempt):
    """Returns how long to wait before retrying, or None if retrying won't help"""
    if response.status_code >= 500:
        return 2 ** attempt

    if response.status_code in (403, 429):
        if "retry-after" in response.headers:
            return int(response.headers["retry-after"])
        if response.headers.get("x-ratelimit-remaining") == "0":
            return max(int(response.headers["x-ratelimit-reset"]) - int(time.time()), 0) + 1
        if response.status_code == 429 or "rate limit" in response.text.lower():
            return SECONDARY_RATE_LIMIT_WAIT_SECONDS * attempt

    return None
