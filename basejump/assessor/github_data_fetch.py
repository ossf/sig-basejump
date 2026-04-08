"""GitHub repository-data fetch utilities for alignment assessment."""

from __future__ import annotations

import os
from typing import Any

import requests
from dotenv import load_dotenv

from basejump.assessor.config import Colors


class GitHubAuth:
    """Authenticated GitHub API client wrapper."""

    def __init__(self) -> None:
        """Load GITHUB_PAT_TOKEN from environment and prepare default headers."""
        load_dotenv()
        self.token = os.getenv("GITHUB_PAT_TOKEN")
        self.headers = self._build_headers()

    def _build_headers(self) -> dict[str, str]:
        """Return GitHub API headers with authorization when token is present."""
        headers = {"Accept": "application/vnd.github+json"}
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        return headers

    def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        timeout: int = 10,
    ) -> requests.Response:
        """Send an authenticated GET request to the target URL."""
        return requests.get(url, headers=self.headers, params=params, timeout=timeout)


_github_auth: GitHubAuth | None = None


def get_github_auth() -> GitHubAuth:
    """Return a singleton GitHubAuth client."""
    global _github_auth
    if _github_auth is None:
        _github_auth = GitHubAuth()
    return _github_auth


def parse_repo_url(repo_url: str) -> tuple[str, str]:
    """Parse owner/repo or GitHub URL into (owner, repo) tuple."""
    value = repo_url.strip().rstrip("/")
    if not value:
        raise ValueError("repository value is empty")

    if value.startswith("https://github.com/"):
        parts = value.split("/")
        if len(parts) < 5 or not parts[-2] or not parts[-1]:
            raise ValueError(f"invalid GitHub URL format: {repo_url}")
        return parts[-2], parts[-1]

    parts = value.split("/")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        raise ValueError(f"invalid repository format: {repo_url}")
    return parts[0], parts[1]


def _extract_community_files(
    community_profile: dict[str, Any] | None,
) -> dict[str, Any]:
    """Return a consistent file mapping from community-profile data."""
    files = (community_profile or {}).get("files", {}) or {}
    return {
        "readme": files.get("readme"),
        "license": files.get("license"),
        "contributing": files.get("contributing"),
        "code_of_conduct": files.get("code_of_conduct"),
        "issue_template": files.get("issue_template"),
        "pull_request_template": files.get("pull_request_template"),
        "security": files.get("security"),
    }


def _get_json_if_200(
    auth: GitHubAuth,
    url: str,
    *,
    timeout: int,
) -> dict[str, Any] | list[Any] | None:
    """Fetch JSON payload from endpoint, returning parsed JSON only on HTTP 200.

    Prints warnings on 403 (rate limit) or 401 (auth failure).
    """
    response = auth.get(url, timeout=timeout)
    if response.status_code == 200:
        return response.json()
    if response.status_code == 403:
        remaining = response.headers.get("X-RateLimit-Remaining", "?")
        print(
            f"{Colors.YELLOW}\u26a0 GitHub API rate limit hit (remaining: {remaining}). "
            f"Set GITHUB_PAT_TOKEN for higher limits.{Colors.ENDC}"
        )
    elif response.status_code == 401:
        print(
            f"{Colors.YELLOW}\u26a0 GitHub API authentication failed. "
            f"Check your GITHUB_PAT_TOKEN.{Colors.ENDC}"
        )
    return None


def fetch_comprehensive_repo_data(
    repo_url: str,
    timeout: int = 15,
) -> dict[str, Any] | None:
    """Fetch repository data used by automated alignment checks.

    Inputs:
        - repo_url: Repository URL or owner/repo identifier
        - timeout: Request timeout in seconds
    Outputs:
        - Repository-data dictionary, or None when parsing/fetching fails
    """
    try:
        owner, repo = parse_repo_url(repo_url)
        auth = get_github_auth()

        if not auth.token:
            print(
                f"{Colors.YELLOW}\u26a0 No GITHUB_PAT_TOKEN set \u2014 running unauthenticated "
                f"(60 requests/hour limit).{Colors.ENDC}"
            )

        community_url = f"https://api.github.com/repos/{owner}/{repo}/community/profile"
        community_profile = _get_json_if_200(auth, community_url, timeout=timeout)

        repo_metadata_url = f"https://api.github.com/repos/{owner}/{repo}"
        repo_metadata = _get_json_if_200(auth, repo_metadata_url, timeout=timeout)

        languages_url = f"https://api.github.com/repos/{owner}/{repo}/languages"
        languages = _get_json_if_200(auth, languages_url, timeout=timeout)

        root_contents_url = f"https://api.github.com/repos/{owner}/{repo}/contents/"
        root_contents = _get_json_if_200(auth, root_contents_url, timeout=timeout)

        releases_url = (
            f"https://api.github.com/repos/{owner}/{repo}/releases?per_page=5"
        )
        releases = _get_json_if_200(auth, releases_url, timeout=timeout)

        default_branch = "main"
        if isinstance(repo_metadata, dict):
            default_branch = str(repo_metadata.get("default_branch") or "main")
        tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{default_branch}?recursive=1"
        repo_tree = _get_json_if_200(auth, tree_url, timeout=timeout)

        files = _extract_community_files(
            community_profile if isinstance(community_profile, dict) else None
        )

        if files.get("security") is None:
            security_locations = [
                f"https://api.github.com/repos/{owner}/{repo}/contents/SECURITY.md",
                f"https://api.github.com/repos/{owner}/{repo}/contents/.github/SECURITY.md",
            ]
            for security_url in security_locations:
                security_payload = _get_json_if_200(auth, security_url, timeout=timeout)
                if security_payload is not None:
                    files["security"] = security_payload
                    break

        return {
            "owner": owner,
            "repo": repo,
            "url": f"https://github.com/{owner}/{repo}",
            "community_profile": (
                community_profile if isinstance(community_profile, dict) else None
            ),
            "repo_metadata": repo_metadata if isinstance(repo_metadata, dict) else None,
            "languages": languages if isinstance(languages, dict) else None,
            "root_contents": root_contents if isinstance(root_contents, list) else None,
            "releases": releases if isinstance(releases, list) else None,
            "repo_tree": repo_tree if isinstance(repo_tree, dict) else None,
            "files": files,
            "branch_protection": None,
            "org_data": None,
            "workflows": [],
        }
    except Exception as error:
        print(f"{Colors.DIM}[Error fetching repo data: {error}]{Colors.ENDC}")
        return None
