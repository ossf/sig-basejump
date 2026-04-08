"""Base class for automated check implementations."""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

if TYPE_CHECKING:
    from .repository_assessment_input import RepositoryAssessmentInput


class AssessmentCheckBase:
    """Base class for all automatic requirement checks."""

    requirement_id: str = ""
    description: str = ""
    data_sources_required: Tuple[str, ...] = ()

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute one automated alignment check. Returns True/False/None."""
        return None

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build a human-readable reason string. Subclasses should override."""
        description = self.description.strip() or "No description provided."
        if result is True:
            return f"Passed because check condition evaluated to true: {description}"
        if result is False:
            return f"Failed because check condition evaluated to false: {description}"
        sources = ", ".join(self.data_sources_required) or "unknown sources"
        return f"Skipped because required data was unavailable or check not applicable (sources: {sources})."
