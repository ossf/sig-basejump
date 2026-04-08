"""Auto-check for OSPS-QA-01.02: Public commit history is available.

Requirement: The version control system MUST contain a publicly readable record of
all changes made, who made the changes, and when the changes were made.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase


class PublicHistoryEvaluation(TypedDict):
    """Typed evaluation record for public VCS history visibility."""

    insufficient_data: bool
    is_public_repo: bool | None


class OspsQa0102Check(AssessmentCheckBase):
    """Check for OSPS-QA-01.02 public VCS change history visibility.

    Uses repository visibility metadata to verify commit history is publicly readable.
    """

    requirement_id = "OSPS-QA-01.02"
    description = "Version control contains publicly readable record of all changes."
    data_sources_required = ("github",)

    def _build_public_history_evaluation(
        self,
        *,
        insufficient_data: bool,
        is_public_repo: bool | None,
    ) -> PublicHistoryEvaluation:
        """Build a typed public-history evaluation record."""
        return {
            "insufficient_data": insufficient_data,
            "is_public_repo": is_public_repo,
        }

    def _is_public_repo(self, repo_metadata: dict | None) -> bool | None:
        """Determine whether repository metadata indicates public visibility."""
        if not repo_metadata:
            return None

        private_flag = repo_metadata.get("private")
        if isinstance(private_flag, bool):
            return not private_flag

        visibility = str(repo_metadata.get("visibility") or "").lower()
        if visibility:
            if visibility == "public":
                return True
            if visibility in {"private", "internal"}:
                return False

        return None

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute automated QA-01.02 public commit-history visibility check.

        Inputs:
            - context: RepositoryAssessmentInput with repo_metadata
        Outputs:
            - True when repository is public
            - False when repository is private/internal
            - None when metadata is unavailable or inconclusive
        """
        is_public = self._is_public_repo(context.repo_metadata)
        self.last_public_history_evaluation = self._build_public_history_evaluation(
            insufficient_data=is_public is None,
            is_public_repo=is_public,
        )
        return is_public

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-QA-01.02 public commit history check.

        Inputs:
            - context: RepositoryAssessmentInput (unused, evidence is on self)
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        evaluation = cast(
            PublicHistoryEvaluation,
            getattr(
                self,
                "last_public_history_evaluation",
                self._build_public_history_evaluation(
                    insufficient_data=True,
                    is_public_repo=None,
                ),
            ),
        )
        if result is True:
            return "Passed because public commit history was detected via repository metadata/API."
        if result is False:
            return "Failed because public commit history could not be verified."
        if evaluation["insufficient_data"]:
            return "Skipped because commit history data was unavailable."
        return "Skipped because commit history data was unavailable."
