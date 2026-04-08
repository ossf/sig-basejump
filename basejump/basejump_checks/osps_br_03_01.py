"""Auto-check for OSPS-BR-03.01: Official project channel URIs use HTTPS.

Requirement: When the project lists a URI as an official project channel,
that URI MUST be exclusively delivered using encrypted channels.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase
from ..assessor.http_url_live_check import evaluate_encrypted_uri


class UrlEvaluation(TypedDict):
    """Typed URL evaluation record for one official channel URI."""

    secure: bool | None
    reason_code: str
    original_url: str
    final_url: str | None


class OspsBr0301Check(AssessmentCheckBase):
    """Check for OSPS-BR-03.01: Official project channel URIs use HTTPS.

    Checks if the repository's homepage URL (if set) uses HTTPS instead of HTTP.
    """

    requirement_id = "OSPS-BR-03.01"
    description = "When the project lists a URI as an official project channel, that URI MUST be exclusively delivered using encrypted channels."
    data_sources_required = ("github", "github_repo_metadata")

    OFFICIAL_CHANNEL_FIELDS = (
        "homepage",
        "html_url",
        "clone_url",
        "svn_url",
        "ssh_url",
    )

    def _build_url_evaluation(
        self,
        *,
        secure: bool | None,
        reason_code: str,
        original_url: str,
        final_url: str | None,
    ) -> UrlEvaluation:
        """Build a typed URL evaluation record."""
        return {
            "secure": secure,
            "reason_code": reason_code,
            "original_url": original_url,
            "final_url": final_url,
        }

    def _collect_channel_urls(self, repo_meta: dict) -> list[str]:
        """Extract non-empty URL values from known channel metadata fields."""
        urls: list[str] = []
        for field in self.OFFICIAL_CHANNEL_FIELDS:
            value = repo_meta.get(field)
            if isinstance(value, str) and value.strip():
                urls.append(value.strip())
        return urls

    def _record_unavailable_repo_metadata(self) -> None:
        """Record a skipped-state evaluation when metadata was not fetched."""
        self.last_url_evaluations.append(
            self._build_url_evaluation(
                secure=None,
                reason_code="repo_metadata_unavailable",
                original_url="",
                final_url=None,
            )
        )

    def _record_empty_repo_metadata(self) -> None:
        """Record a skipped-state evaluation when metadata payload is empty."""
        self.last_url_evaluations.append(
            self._build_url_evaluation(
                secure=None,
                reason_code="repo_metadata_empty",
                original_url="",
                final_url=None,
            )
        )

    def _record_no_configured_channels(self) -> None:
        """Record a passing evaluation when no official channels are configured."""
        self.last_url_evaluations.append(
            self._build_url_evaluation(
                secure=True,
                reason_code="no_channels_configured",
                original_url="",
                final_url=None,
            )
        )

    def _find_first_insecure_evaluation(
        self, evaluations: list[UrlEvaluation]
    ) -> UrlEvaluation | None:
        """Return the first failing official channel result, if present."""
        for evaluation in evaluations:
            if not evaluation["secure"]:
                return evaluation
        return None

    def _build_pass_reason(self, evaluation: UrlEvaluation) -> str:
        """Map the first successful evaluation to a user-facing reason string."""
        reason_code = evaluation["reason_code"]
        original = evaluation["original_url"] or "<none>"
        final = evaluation["final_url"] or "<none>"
        if reason_code == "https_with_http_redirect":
            return (
                "Passed because configured homepage is HTTPS and implicit HTTP endpoint "
                f"automatically upgrades to HTTPS (resolved={final})."
            )
        if reason_code == "https_without_http_redirect":
            return (
                "Failed because configured homepage is HTTPS but implicit HTTP endpoint "
                f"did not upgrade to HTTPS (resolved={final})."
            )
        if reason_code == "redirected_to_https":
            return (
                "Passed because homepage URI redirected from HTTP to HTTPS "
                f"(original={original}, resolved={final})."
            )
        if reason_code == "direct_https":
            return f"Passed because homepage URI is directly HTTPS: {original}"
        if reason_code == "no_homepage_configured":
            return "Passed because no homepage URI is configured."
        return (
            "Passed because homepage URI did not resolve to insecure HTTP "
            f"(original={original}, resolved={final}, reason={reason_code})."
        )

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute the automated check for HTTPS on project channel URIs.

        Inputs:
            - context: RepositoryAssessmentInput with repo_metadata
        Outputs:
            - True if homepage uses HTTPS or not set
            - False if homepage uses HTTP
            - None if repo metadata is missing or empty
        """
        self.last_url_evaluations: list[UrlEvaluation] = []
        repo_meta = context.repo_metadata
        if repo_meta is None:
            self._record_unavailable_repo_metadata()
            return None

        if not repo_meta:
            self._record_empty_repo_metadata()
            return None

        channel_urls = self._collect_channel_urls(repo_meta)

        # If no official channels are configured, requirement does not apply.
        if not channel_urls:
            self._record_no_configured_channels()
            return True

        for url in channel_urls:
            evaluation = cast(UrlEvaluation, evaluate_encrypted_uri(url))
            self.last_url_evaluations.append(evaluation)

        return all(bool(item["secure"]) for item in self.last_url_evaluations)

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-BR-03.01 channel URI encryption check.

        Inputs:
            - context: RepositoryAssessmentInput (unused, evidence is on self)
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        evaluations = cast(
            list[UrlEvaluation], getattr(self, "last_url_evaluations", [])
        )
        if not evaluations:
            if result is True:
                return "Passed because no official channel URIs were detected."
            if result is False:
                return "Failed because official channel URI encryption status could not be verified."
            return "Skipped because official channel URI data was unavailable."

        insecure = self._find_first_insecure_evaluation(evaluations)
        if insecure:
            original = insecure["original_url"] or "<unknown>"
            final = insecure["final_url"] or "<unresolved>"
            return (
                "Failed because at least one official channel URI was not encrypted after resolution "
                f"(original={original}, resolved={final}, reason={insecure['reason_code']})."
            )

        return self._build_pass_reason(evaluations[0])
