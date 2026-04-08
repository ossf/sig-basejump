"""Auto-check for OSPS-LE-03.01: License maintained in LICENSE file.

Requirement: While active, the license for the source code MUST be maintained in the corresponding
repository's LICENSE file, COPYING file, or LICENSE/ directory.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase


class SourceLicenseEvaluation(TypedDict):
    """Typed evaluation record for source-license file evidence."""

    insufficient_data: bool
    has_repo_license: bool


class OspsLe0301Check(AssessmentCheckBase):
    """Check for OSPS-LE-03.01 source-license file presence.

    Uses GitHub community-profile license metadata as evidence.
    """

    requirement_id = "OSPS-LE-03.01"
    description = "License maintained in LICENSE file or similar."
    data_sources_required = ("github",)

    def _build_source_license_evaluation(
        self,
        *,
        insufficient_data: bool,
        has_repo_license: bool,
    ) -> SourceLicenseEvaluation:
        """Build a typed source-license file evaluation record."""
        return {
            "insufficient_data": insufficient_data,
            "has_repo_license": has_repo_license,
        }

    def _record_missing_files_data(self) -> None:
        """Store a skipped-state evaluation when files metadata is absent."""
        self.last_source_license_evaluation = self._build_source_license_evaluation(
            insufficient_data=True,
            has_repo_license=False,
        )

    def _has_repo_license(self, files: dict | None) -> bool:
        """Check whether files metadata includes a license signal."""
        return bool(files and files.get("license"))

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute automated LE-03.01 source-license location check.

        Inputs:
            - context: RepositoryAssessmentInput with files metadata
        Outputs:
            - True when license metadata is found
            - False when files metadata is present but license is missing
            - None when files metadata is unavailable
        """
        repo_data = context.repo_data or {}
        has_files_data = "files" in repo_data
        files = context.files

        if not has_files_data:
            self._record_missing_files_data()
            return None

        has_repo_license = self._has_repo_license(files)
        self.last_source_license_evaluation = self._build_source_license_evaluation(
            insufficient_data=False,
            has_repo_license=has_repo_license,
        )
        return has_repo_license

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-LE-03.01 source license file presence check.

        Inputs:
            - context: RepositoryAssessmentInput (unused, evidence is on self)
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        evaluation = cast(
            SourceLicenseEvaluation,
            getattr(
                self,
                "last_source_license_evaluation",
                self._build_source_license_evaluation(
                    insufficient_data=True,
                    has_repo_license=False,
                ),
            ),
        )
        if result is False:
            return "Failed because no license artifact was detected in repository metadata."
        if result is None or evaluation["insufficient_data"]:
            return "Skipped because license metadata was unavailable."
        return "Passed because a license artifact was detected (LICENSE/COPYING metadata present)."
