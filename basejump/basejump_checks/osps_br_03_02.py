"""Auto-check for OSPS-BR-03.02: Distribution channels use cryptographically authenticated channels.

Requirement: When the project lists a URI as an official distribution channel,
that channel MUST be protected from adversary-in-the-middle attacks using
cryptographically authenticated channels.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase
from ..assessor.http_url_live_check import evaluate_encrypted_uri


class UrlEvaluation(TypedDict):
    """Typed URL evaluation record for one distribution URI."""

    secure: bool | None
    reason_code: str
    original_url: str
    final_url: str | None


class OspsBr0302Check(AssessmentCheckBase):
    """Check for OSPS-BR-03.02: Distribution channels use cryptographically authenticated channels.

    Checks release download URLs and homepage for HTTPS.
    """

    requirement_id = "OSPS-BR-03.02"
    description = "When the project lists a URI as an official distribution channel, that channel MUST be protected from adversary-in-the-middle attacks using cryptographically authenticated channels."
    data_sources_required = ("github", "github_repo_metadata")

    HOMEPAGE_DISTRIBUTION_HINTS = (
        "download",
        "release",
        "artifact",
        "binary",
        "package",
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

    def _collect_distribution_urls(
        self, repo_meta: dict | None, releases: list | None
    ) -> list[str]:
        """Collect likely official distribution URLs from metadata and releases."""
        urls: list[str] = []

        if repo_meta:
            downloads_url = repo_meta.get("downloads_url")
            if (
                isinstance(downloads_url, str)
                and downloads_url
                and "{" not in downloads_url
            ):
                urls.append(downloads_url)

            homepage = repo_meta.get("homepage")
            if isinstance(homepage, str) and homepage:
                homepage_lower = homepage.lower()
                if any(
                    hint in homepage_lower for hint in self.HOMEPAGE_DISTRIBUTION_HINTS
                ):
                    urls.append(homepage)

        if releases:
            for release in releases:
                tarball = release.get("tarball_url")
                zipball = release.get("zipball_url")
                if tarball:
                    urls.append(tarball)
                if zipball:
                    urls.append(zipball)

                for asset in release.get("assets", []):
                    download_url = asset.get("browser_download_url")
                    if download_url:
                        urls.append(download_url)

        return urls

    def _record_no_distribution_urls(self) -> None:
        """Record a passing evaluation when no distribution URLs were detected."""
        self.last_url_evaluations.append(
            self._build_url_evaluation(
                secure=True,
                reason_code="no_distribution_urls_detected",
                original_url="",
                final_url=None,
            )
        )

    def _find_first_insecure_evaluation(
        self, evaluations: list[UrlEvaluation]
    ) -> UrlEvaluation | None:
        """Return the first failing distribution result, if present."""
        for evaluation in evaluations:
            if not evaluation["secure"]:
                return evaluation
        return None

    def _count_reason_code_matches(
        self, evaluations: list[UrlEvaluation], reason_code: str
    ) -> int:
        """Count evaluations matching a specific reason code."""
        return sum(1 for item in evaluations if item["reason_code"] == reason_code)

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute the automated check for HTTPS on distribution URIs.

        Inputs:
            - context: RepositoryAssessmentInput with releases and repo_metadata
        Outputs:
            - True if all distribution URLs use HTTPS
            - False if any use HTTP
            - None if repo metadata is missing or empty
        """
        repo_data = context.repo_data or {}
        repo_meta = context.repo_metadata
        releases = context.releases

        has_repo_metadata_data = "repo_metadata" in repo_data
        has_releases_data = "releases" in repo_data
        if not has_repo_metadata_data and not has_releases_data:
            return None

        urls_to_check = self._collect_distribution_urls(repo_meta, releases)
        self.last_url_evaluations: list[UrlEvaluation] = []

        # If no URLs to check, requirement doesn't apply
        if not urls_to_check:
            self._record_no_distribution_urls()
            return True

        # Check all URLs for HTTPS
        for url in urls_to_check:
            evaluation = cast(UrlEvaluation, evaluate_encrypted_uri(url))
            self.last_url_evaluations.append(evaluation)
            if not evaluation["secure"]:
                return False

        # All URLs use HTTPS or non-HTTP protocols
        return True

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-BR-03.02 distribution URI encryption check.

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
                return "Passed because no distribution URIs were detected."
            if result is False:
                return "Failed because distribution URI encryption status could not be verified."
            return "Skipped because distribution URI data was unavailable."

        insecure = self._find_first_insecure_evaluation(evaluations)
        if insecure:
            original = insecure["original_url"] or "<unknown>"
            final = insecure["final_url"] or "<unresolved>"
            return (
                "Failed because at least one distribution URI was not encrypted after resolution "
                f"(original={original}, resolved={final}, reason={insecure['reason_code']})."
            )

        redirected_count = self._count_reason_code_matches(
            evaluations, "redirected_to_https"
        )
        direct_https_count = self._count_reason_code_matches(
            evaluations, "direct_https"
        )
        return (
            "Passed because all distribution URIs were encrypted "
            f"(direct_https={direct_https_count}, redirected_to_https={redirected_count})."
        )
