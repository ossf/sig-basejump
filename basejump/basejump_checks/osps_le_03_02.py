"""Auto-check for OSPS-LE-03.02: License included in releases.

Requirement: While active, the license for the released software assets MUST be included in the
released source code, or in a LICENSE file, COPYING file, or LICENSE/ directory alongside the
corresponding release assets.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase


class ReleaseLicenseEvaluation(TypedDict):
    """Typed evaluation record for release-license evidence."""

    insufficient_data: bool
    release_count: int
    has_repo_license: bool
    has_release_asset_license: bool
    matched_release_asset: str | None


class OspsLe0302Check(AssessmentCheckBase):
    """Check for OSPS-LE-03.02: License included in releases.

    Treats repository license files as evidence for license inclusion in
    released source archives, and checks release assets for license-like files.
    """

    requirement_id = "OSPS-LE-03.02"
    description = "License included in releases (LICENSE file exists in repo)."
    data_sources_required = ("github",)

    def _build_release_license_evaluation(
        self,
        *,
        insufficient_data: bool,
        release_count: int,
        has_repo_license: bool,
        has_release_asset_license: bool,
        matched_release_asset: str | None,
    ) -> ReleaseLicenseEvaluation:
        """Build a typed release-license evaluation record."""
        return {
            "insufficient_data": insufficient_data,
            "release_count": release_count,
            "has_repo_license": has_repo_license,
            "has_release_asset_license": has_release_asset_license,
            "matched_release_asset": matched_release_asset,
        }

    def _record_insufficient_release_data(self) -> None:
        """Store a skipped-state evaluation when files and releases data are absent."""
        self.last_release_license_evaluation = self._build_release_license_evaluation(
            insufficient_data=True,
            release_count=0,
            has_repo_license=False,
            has_release_asset_license=False,
            matched_release_asset=None,
        )

    def _release_assets_include_license(
        self, releases: list
    ) -> tuple[bool, str | None]:
        """Scan release asset names for LICENSE/COPYING file indicators."""
        for release in releases:
            assets = release.get("assets", []) if isinstance(release, dict) else []
            for asset in assets:
                name = str(asset.get("name") or "")
                lowered_name = name.lower()
                if not lowered_name:
                    continue
                if "license" in lowered_name or "copying" in lowered_name:
                    return True, name
        return False, None

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute the automated check for license in releases.

        Inputs:
            - context: RepositoryAssessmentInput with GitHub data
        Outputs:
            - True if release-license evidence is found or no releases exist
            - False if releases exist without license evidence
            - None if required data is unavailable
        """
        files = context.files
        releases = context.releases
        repo_data = context.repo_data or {}
        has_files_data = "files" in repo_data
        has_releases_data = "releases" in repo_data

        if not has_files_data and not has_releases_data:
            self._record_insufficient_release_data()
            return None

        has_repo_license = bool(files and files.get("license"))

        release_count = len(releases) if isinstance(releases, list) else 0
        has_release_asset_license = False
        matched_release_asset = None

        if isinstance(releases, list):
            has_release_asset_license, matched_release_asset = (
                self._release_assets_include_license(releases)
            )

        self.last_release_license_evaluation = self._build_release_license_evaluation(
            insufficient_data=False,
            release_count=release_count,
            has_repo_license=has_repo_license,
            has_release_asset_license=has_release_asset_license,
            matched_release_asset=matched_release_asset,
        )

        # If there are no releases, this control is treated as not applicable.
        if isinstance(releases, list) and release_count == 0:
            return True

        # If repository has a LICENSE file, released source archives include it.
        if has_repo_license:
            return True

        # Fallback: explicit license file distributed with release assets.
        if has_release_asset_license:
            return True

        # If releases exist and no license evidence was found, fail.
        if isinstance(releases, list) and release_count > 0:
            return False

        # Releases unavailable and no repository license signal -> unknown.
        return None

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-LE-03.02 license in releases check.

        Inputs:
            - context: RepositoryAssessmentInput (unused, evidence is on self)
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        evaluation = cast(
            ReleaseLicenseEvaluation,
            getattr(
                self,
                "last_release_license_evaluation",
                self._build_release_license_evaluation(
                    insufficient_data=True,
                    release_count=0,
                    has_repo_license=False,
                    has_release_asset_license=False,
                    matched_release_asset=None,
                ),
            ),
        )
        if result is False:
            return "Failed because no release license evidence was detected in repository metadata or release assets."
        if result is None or evaluation["insufficient_data"]:
            return "Skipped because license metadata was unavailable."
        if evaluation["release_count"] == 0:
            return "Passed because no releases were detected, so release license packaging was not required."
        if evaluation["has_repo_license"]:
            return "Passed because a repository license artifact was detected and will be included in released source archives."
        return (
            "Passed because release assets included a license artifact "
            f"(matched_asset={evaluation['matched_release_asset']})."
        )
