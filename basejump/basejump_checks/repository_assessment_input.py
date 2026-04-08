"""Repository assessment input for auto checks."""

from dataclasses import dataclass
from typing import Any


@dataclass
class RepositoryAssessmentInput:
    """Assessment input data passed to auto checks for one repository scan.

    Properties provide typed access to sections of the repo_data payload
    fetched by fetch_comprehensive_repo_data(). Each property returns its
    section or a safe default (None or empty) when data is unavailable.

    CalledBy:
        - basejump.assessor.runners.run_auto_only_scan
        - basejump.basejump_assessor.main
    """

    # Comprehensive repository data payload from fetch_comprehensive_repo_data().
    #
    # Top-level keys:
    #   owner: str
    #   repo: str
    #   url: str
    #   community_profile: dict | None  — GET /repos/{owner}/{repo}/community/profile
    #   repo_metadata: dict | None      — GET /repos/{owner}/{repo}
    #   languages: dict | None          — GET /repos/{owner}/{repo}/languages
    #   root_contents: list | None      — GET /repos/{owner}/{repo}/contents/
    #   releases: list | None           — GET /repos/{owner}/{repo}/releases?per_page=5
    #   files: dict                     — readme, license, contributing, code_of_conduct,
    #                                     issue_template, pull_request_template, security
    #   repo_tree: dict | None          — GET /repos/{owner}/{repo}/git/trees/{branch}?recursive=1
    #   branch_protection: dict|{}|None — GET /repos/{owner}/{repo}/branches/{branch}/protection
    #   org_data: dict | None           — GET /orgs/{owner} (when owner is an org)
    #   workflows: list[dict]           — .github/workflows/*.yml|*.yaml
    repo_data: dict | None = None

    def _get_repo_section(self, section_name: str, default: Any = None) -> Any:
        """Return one section from repo_data, or default when unavailable."""
        if not self.repo_data:
            return default
        return self.repo_data.get(section_name, default)

    @property
    def files(self) -> dict:
        """Normalized file metadata (readme, license, contributing, etc.)."""
        return self._get_repo_section("files", {})

    @property
    def repo_metadata(self) -> dict | None:
        """Repository metadata (has_issues, homepage, visibility, etc.)."""
        return self._get_repo_section("repo_metadata")

    @property
    def languages(self) -> dict | None:
        """Language-to-bytes mapping."""
        return self._get_repo_section("languages")

    @property
    def root_contents(self) -> list | None:
        """Repository root directory entries."""
        return self._get_repo_section("root_contents")

    @property
    def releases(self) -> list | None:
        """Recent repository releases (up to 5)."""
        return self._get_repo_section("releases")

    @property
    def repo_tree(self) -> dict | None:
        """Full recursive repository tree."""
        return self._get_repo_section("repo_tree")

    @property
    def branch_protection(self) -> dict | None:
        """Branch protection rules. Empty dict means explicitly unprotected."""
        return self._get_repo_section("branch_protection")

    @property
    def org_data(self) -> dict | None:
        """Organization data, or None if owner is a user."""
        return self._get_repo_section("org_data")

    @property
    def workflows(self) -> list:
        """Workflow file contents from .github/workflows/."""
        return self._get_repo_section("workflows", [])

    def has_data(self) -> bool:
        """Check whether repository assessment data was provided."""
        return self.repo_data is not None
