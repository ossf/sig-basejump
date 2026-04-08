"""Auto-check for OSPS-LE-02.02: Released software assets have OSI/FSF approved license.

Requirement: While active, the license for the released software assets MUST meet
the OSI Open Source Definition or the FSF Free Software Definition.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase, OSI_LICENSES


class ReleaseAssetLicenseEvaluation(TypedDict):
    """Typed evaluation record for released-asset license evidence."""

    insufficient_data: bool
    release_count: int
    has_license_signal: bool
    license_key: str | None
    license_approved: bool


class OspsLe0202Check(AssessmentCheckBase):
    """Check for OSPS-LE-02.02: Released assets have OSI-approved license.

    Uses repository license metadata as primary evidence for released-asset
    licensing, incorporating release presence to distinguish states.
    """

    requirement_id = "OSPS-LE-02.02"
    description = "Released software assets have an OSI/FSF approved license."
    data_sources_required = ("github",)

    def _build_release_asset_license_evaluation(
        self,
        *,
        insufficient_data: bool,
        release_count: int,
        has_license_signal: bool,
        license_key: str | None,
        license_approved: bool,
    ) -> ReleaseAssetLicenseEvaluation:
        """Build a typed released-asset license evaluation record."""
        return {
            "insufficient_data": insufficient_data,
            "release_count": release_count,
            "has_license_signal": has_license_signal,
            "license_key": license_key,
            "license_approved": license_approved,
        }

    def _record_insufficient_release_license_data(self) -> None:
        """Store a skipped-state evaluation when files and releases data are absent."""
        self.last_release_asset_license_evaluation = (
            self._build_release_asset_license_evaluation(
                insufficient_data=True,
                release_count=0,
                has_license_signal=False,
                license_key=None,
                license_approved=False,
            )
        )

    def _extract_license_key(self, files: dict | None) -> str | None:
        """Read the normalized files.license.key field from GitHub metadata."""
        license_info = files.get("license") if files else None
        if not isinstance(license_info, dict):
            return None
        return license_info.get("key")

    def _is_approved_license_key(self, license_key: str | None) -> bool:
        """Check whether a license key is in the approved OSI/FSF set."""
        if not license_key:
            return False
        return str(license_key).lower() in OSI_LICENSES

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute the automated check for released assets license.

        Inputs:
            - context: RepositoryAssessmentInput with GitHub data
        Outputs:
            - True if approved license evidence exists for released assets
            - False if releases exist and license evidence is missing/unapproved
            - None if no data available
        """
        repo_data = context.repo_data or {}
        has_files_data = "files" in repo_data
        has_releases_data = "releases" in repo_data

        if not has_files_data and not has_releases_data:
            self._record_insufficient_release_license_data()
            return None

        files = context.files
        releases = context.releases
        release_count = len(releases) if isinstance(releases, list) else 0

        license_info = files.get("license") if files else None
        license_key = self._extract_license_key(files)
        license_approved = self._is_approved_license_key(license_key)

        self.last_release_asset_license_evaluation = (
            self._build_release_asset_license_evaluation(
                insufficient_data=False,
                release_count=release_count,
                has_license_signal=bool(license_info),
                license_key=license_key,
                license_approved=license_approved,
            )
        )

        # No releases means this released-asset control is not applicable.
        if has_releases_data and release_count == 0:
            return True

        # Approved repository license is used as evidence for released assets.
        if license_approved:
            return True

        # If releases exist and no approved signal is found, fail.
        if has_releases_data and release_count > 0:
            return False

        # Releases data unavailable and no approved signal -> unknown.
        return None

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-LE-02.02 released asset license check.

        Inputs:
            - context: RepositoryAssessmentInput with files metadata
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        evaluation = cast(
            ReleaseAssetLicenseEvaluation,
            getattr(
                self,
                "last_release_asset_license_evaluation",
                self._build_release_asset_license_evaluation(
                    insufficient_data=True,
                    release_count=0,
                    has_license_signal=False,
                    license_key=None,
                    license_approved=False,
                ),
            ),
        )
        license_key = evaluation["license_key"] or "<unknown>"
        if result is True:
            if evaluation["release_count"] == 0:
                return "Passed because no releases were detected, so released-asset license evidence was not required."
            return (
                "Passed because an OSI/FSF-aligned license was detected "
                f"(license_key={license_key})."
            )
        if result is False:
            if not evaluation["has_license_signal"]:
                return "Failed because no license artifact was detected in repository metadata."
            return (
                "Failed because detected license is not in the approved OSI/FSF set "
                f"(license_key={license_key})."
            )
        return "Skipped because license metadata was unavailable."
