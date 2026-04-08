"""Auto-check for OSPS-LE-02.01: OSI-approved license exists.

Requirement: While active, the license for the source code MUST meet the OSI Open Source
Definition or the FSF Free Software Definition.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase, OSI_LICENSES


class SourceLicenseApprovalEvaluation(TypedDict):
    """Typed evaluation record for source-license approval evidence."""

    insufficient_data: bool
    has_license_signal: bool
    license_key: str | None
    license_approved: bool


class OspsLe0201Check(AssessmentCheckBase):
    """Check for OSPS-LE-02.01 source-license OSI/FSF approval.

    Evaluates repository license metadata against an approved-license allowlist.
    """

    requirement_id = "OSPS-LE-02.01"
    description = "Repository contains an OSI-approved license."
    data_sources_required = ("github",)

    def _build_source_license_approval_evaluation(
        self,
        *,
        insufficient_data: bool,
        has_license_signal: bool,
        license_key: str | None,
        license_approved: bool,
    ) -> SourceLicenseApprovalEvaluation:
        """Build a typed source-license approval evaluation record."""
        return {
            "insufficient_data": insufficient_data,
            "has_license_signal": has_license_signal,
            "license_key": license_key,
            "license_approved": license_approved,
        }

    def _record_insufficient_license_data(self) -> None:
        """Store a skipped-state evaluation when files metadata is missing."""
        self.last_source_license_approval_evaluation = (
            self._build_source_license_approval_evaluation(
                insufficient_data=True,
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
        """Execute automated LE-02.01 source-license approval check.

        Inputs:
            - context: RepositoryAssessmentInput with files metadata
        Outputs:
            - True when approved license key is present
            - False when unapproved or missing license key
            - None when files metadata is unavailable
        """
        repo_data = context.repo_data or {}
        has_files_data = "files" in repo_data

        if not has_files_data:
            self._record_insufficient_license_data()
            return None

        files = context.files
        license_info = files.get("license") if files else None
        license_key = self._extract_license_key(files)

        license_approved = self._is_approved_license_key(license_key)
        self.last_source_license_approval_evaluation = (
            self._build_source_license_approval_evaluation(
                insufficient_data=False,
                has_license_signal=bool(license_info),
                license_key=license_key,
                license_approved=license_approved,
            )
        )
        return license_approved

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-LE-02.01 source license approval check.

        Inputs:
            - context: RepositoryAssessmentInput with files metadata
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        evaluation = cast(
            SourceLicenseApprovalEvaluation,
            getattr(
                self,
                "last_source_license_approval_evaluation",
                self._build_source_license_approval_evaluation(
                    insufficient_data=True,
                    has_license_signal=False,
                    license_key=None,
                    license_approved=False,
                ),
            ),
        )
        license_key = evaluation["license_key"] or "<unknown>"
        if result is True:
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
