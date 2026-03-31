"""
DevIntel — GitHub API Integration Layer
Google/Apple/Microsoft-grade data fetching with robust error handling.
"""

import urllib.request
import urllib.error
import json
import time
from typing import Optional


BASE_URL = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "DevIntel-Platform/1.0",
    "X-GitHub-Api-Version": "2022-11-28",
}


class GitHubAPIError(Exception):
    """Custom exception for GitHub API errors."""
    def __init__(self, message: str, status_code: int = 0):
        super().__init__(message)
        self.status_code = status_code


def _make_request(url: str, token: Optional[str] = None) -> dict | list:
    """
    Low-level HTTP GET request to GitHub API.
    Returns parsed JSON data or raises GitHubAPIError.
    Extensible: add token auth, retry logic, rate-limit handling here.
    """
    headers = dict(HEADERS)
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        try:
            msg = json.loads(body).get("message", str(e))
        except Exception:
            msg = str(e)
        raise GitHubAPIError(f"HTTP {e.code}: {msg}", status_code=e.code)
    except urllib.error.URLError as e:
        raise GitHubAPIError(f"Network error: {e.reason}")
    except json.JSONDecodeError:
        raise GitHubAPIError("Failed to parse API response.")
    except Exception as e:
        raise GitHubAPIError(f"Unexpected error: {e}")


def fetch_profile(username: str, token: Optional[str] = None) -> dict:
    """
    Fetch full GitHub user profile.
    Returns dict with: login, name, bio, followers, following,
    public_repos, public_gists, created_at, updated_at, avatar_url, html_url, company, location, blog.
    """
    url = f"{BASE_URL}/users/{username}"
    data = _make_request(url, token)
    return {
        "login": data.get("login", ""),
        "name": data.get("name") or data.get("login", ""),
        "bio": data.get("bio") or "",
        "avatar_url": data.get("avatar_url", ""),
        "html_url": data.get("html_url", ""),
        "company": data.get("company") or "",
        "location": data.get("location") or "",
        "blog": data.get("blog") or "",
        "followers": data.get("followers", 0),
        "following": data.get("following", 0),
        "public_repos": data.get("public_repos", 0),
        "public_gists": data.get("public_gists", 0),
        "created_at": data.get("created_at", ""),
        "updated_at": data.get("updated_at", ""),
    }


def fetch_events(username: str, token: Optional[str] = None, pages: int = 3) -> list:
    """
    Fetch recent public activity events for a user.
    Paginates up to `pages` pages (100 events/page max).
    Returns list of raw event dicts.
    Extensible: increase pages for deeper history.
    """
    all_events = []
    for page in range(1, pages + 1):
        url = f"{BASE_URL}/users/{username}/events?per_page=100&page={page}"
        try:
            events = _make_request(url, token)
            if not events:
                break
            all_events.extend(events)
            time.sleep(0.1)  # respectful rate limiting
        except GitHubAPIError:
            break
    return all_events


def fetch_repositories(username: str, token: Optional[str] = None, per_page: int = 100) -> list:
    """
    Fetch all public repositories for a user.
    Returns list of repo dicts with key metrics.
    Extensible: add sorting, language filtering.
    """
    url = f"{BASE_URL}/users/{username}/repos?per_page={per_page}&sort=updated&type=owner"
    data = _make_request(url, token)
    repos = []
    for r in data:
        repos.append({
            "name": r.get("name", ""),
            "full_name": r.get("full_name", ""),
            "description": r.get("description") or "",
            "language": r.get("language") or "Unknown",
            "stargazers_count": r.get("stargazers_count", 0),
            "forks_count": r.get("forks_count", 0),
            "watchers_count": r.get("watchers_count", 0),
            "open_issues_count": r.get("open_issues_count", 0),
            "html_url": r.get("html_url", ""),
            "created_at": r.get("created_at", ""),
            "updated_at": r.get("updated_at", ""),
            "fork": r.get("fork", False),
            "topics": r.get("topics", []),
            "size": r.get("size", 0),
        })
    return repos


def fetch_avatar_bytes(avatar_url: str) -> Optional[bytes]:
    """
    Download avatar image as bytes for GUI display.
    Returns None on failure (graceful degradation).
    """
    if not avatar_url:
        return None
    try:
        req = urllib.request.Request(avatar_url, headers={"User-Agent": "DevIntel/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.read()
    except Exception:
        return None