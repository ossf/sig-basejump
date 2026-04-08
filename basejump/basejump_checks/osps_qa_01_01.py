"""Auto-check for OSPS-QA-01.01: Source code repository is publicly readable at a static URL.

Requirement: While active, the project's source code repository MUST be publicly readable
at a static URL.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase


class PublicRepoEvaluation(TypedDict):
    """Typed evaluation record for public-repository visibility."""

    insufficient_data: bool
    is_public_repo: bool | None


class OspsQa0101Check(AssessmentCheckBase):
    """Check for OSPS-QA-01.01 source repository public readability.

    Uses repository visibility metadata to verify the repository is publicly readable.
    """

    requirement_id = "OSPS-QA-01.01"
    description = "Source code repository is publicly readable at a static URL."
    data_sources_required = ("github",)

    def _build_public_repo_evaluation(
        self,
        *,
        insufficient_data: bool,
        is_public_repo: bool | None,
    ) -> PublicRepoEvaluation:
        """Build a typed public-repository evaluation record."""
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
        """Execute automated QA-01.01 public repository visibility check.

        Inputs:
            - context: RepositoryAssessmentInput with repo_metadata
        Outputs:
            - True when repository is public
            - False when repository is private/internal
            - None when metadata is unavailable or inconclusive
        """
        is_public = self._is_public_repo(context.repo_metadata)
        self.last_public_repo_evaluation = self._build_public_repo_evaluation(
            insufficient_data=is_public is None,
            is_public_repo=is_public,
        )
        return is_public

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-QA-01.01 public repository check.

        Inputs:
            - context: RepositoryAssessmentInput (unused, evidence is on self)
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        evaluation = cast(
            PublicRepoEvaluation,
            getattr(
                self,
                "last_public_repo_evaluation",
                self._build_public_repo_evaluation(
                    insufficient_data=True,
                    is_public_repo=None,
                ),
            ),
        )
        if result is True:
            return "Passed because repository metadata is publicly accessible via GitHub API."
        if result is False:
            return "Failed because repository metadata was not publicly readable."
        if evaluation["insufficient_data"]:
            return "Skipped because repository metadata was unavailable."
        return "Skipped because repository metadata was unavailable."
