"""Auto-check for OSPS-GV-02.01: Project has public discussion mechanisms.

Requirement: While active, the project MUST have one or more mechanisms for public discussions
about proposed changes and usage obstacles.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase


class DiscussionEvaluation(TypedDict):
    """Typed evaluation record for public discussion channel availability."""

    result: bool | None
    reason_code: str
    has_issues: bool | None
    has_discussions: bool | None


class OspsGv0201Check(AssessmentCheckBase):
    """Check for OSPS-GV-02.01: Public discussion mechanisms exist.

    Checks if GitHub Issues or Discussions are enabled.
    """

    requirement_id = "OSPS-GV-02.01"
    description = (
        "Project has public discussion mechanisms (issues or discussions enabled)."
    )
    data_sources_required = ("github", "github_repo_metadata")

    def _build_discussion_evaluation(
        self,
        *,
        result: bool | None,
        reason_code: str,
        has_issues: bool | None,
        has_discussions: bool | None,
    ) -> DiscussionEvaluation:
        """Build a typed discussion-mechanism evaluation record."""
        return {
            "result": result,
            "reason_code": reason_code,
            "has_issues": has_issues,
            "has_discussions": has_discussions,
        }

    def _record_missing_repo_metadata(self, reason_code: str) -> None:
        """Store a skipped-state evaluation for missing discussion metadata."""
        self.last_discussion_evaluation = self._build_discussion_evaluation(
            result=None,
            reason_code=reason_code,
            has_issues=None,
            has_discussions=None,
        )

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute the automated check for public discussion mechanisms.

        Inputs:
            - context: RepositoryAssessmentInput with repo metadata
        Outputs:
            - True if has_issues or has_discussions is True
            - False if both are False
            - None if repo metadata is missing or empty
        """
        self.last_discussion_evaluation: DiscussionEvaluation = (
            self._build_discussion_evaluation(
                result=None,
                reason_code="repo_metadata_unavailable",
                has_issues=None,
                has_discussions=None,
            )
        )
        repo_meta = context.repo_metadata
        if repo_meta is None:
            self._record_missing_repo_metadata("repo_metadata_unavailable")
            return None

        if not repo_meta:
            self._record_missing_repo_metadata("repo_metadata_empty")
            return None

        has_issues = repo_meta.get("has_issues", False)
        has_discussions = repo_meta.get("has_discussions", False)
        result = has_issues or has_discussions
        self.last_discussion_evaluation = self._build_discussion_evaluation(
            result=result,
            reason_code=(
                "discussion_mechanism_enabled"
                if result
                else "no_discussion_mechanism_detected"
            ),
            has_issues=bool(has_issues),
            has_discussions=bool(has_discussions),
        )

        return result

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-GV-02.01 public discussion mechanism check.

        Inputs:
            - context: RepositoryAssessmentInput with repo_metadata
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        evaluation = cast(
            DiscussionEvaluation,
            getattr(
                self,
                "last_discussion_evaluation",
                self._build_discussion_evaluation(
                    result=None,
                    reason_code="repo_metadata_unavailable",
                    has_issues=None,
                    has_discussions=None,
                ),
            ),
        )
        has_issues = bool(evaluation["has_issues"])
        has_discussions = bool(evaluation["has_discussions"])
        if has_issues or has_discussions:
            return (
                "Passed because at least one public discussion channel is enabled "
                f"(issues={has_issues}, discussions={has_discussions})."
            )
        if result is None:
            return "Skipped because repository discussion metadata was unavailable."
        return (
            "Failed because neither public issues nor discussions are enabled "
            f"(issues={has_issues}, discussions={has_discussions})."
        )
