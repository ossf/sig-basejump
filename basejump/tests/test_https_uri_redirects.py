"""Tests for redirect-aware HTTPS URI checks."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

# Ensure local package imports resolve when the project is not installed.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from basejump.assessor.http_url_live_check import evaluate_encrypted_uri
from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_br_03_01 import OspsBr0301Check


class _FakeResponse:
    """Simple fake response object for mocked requests calls."""

    def __init__(self, url: str):
        self.url = url

    def close(self) -> None:
        return None


class HttpsRedirectCheckTests(unittest.TestCase):
    """Regression tests for BR-03 HTTPS exclusivity rules."""

    @patch("basejump.assessor.http_url_live_check.requests.head")
    def test_br0301_passes_https_when_http_variant_redirects(self, mock_head) -> None:
        mock_head.return_value = _FakeResponse("https://example.org")

        checker = OspsBr0301Check()
        context = RepositoryAssessmentInput(
            repo_data={"repo_metadata": {"homepage": "https://example.org"}}
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_url_evaluations[0]["reason_code"], "https_with_http_redirect"
        )

    @patch("basejump.assessor.http_url_live_check.requests.head")
    def test_br0301_fails_https_when_http_variant_stays_http(self, mock_head) -> None:
        mock_head.return_value = _FakeResponse("http://example.org")

        checker = OspsBr0301Check()
        context = RepositoryAssessmentInput(
            repo_data={"repo_metadata": {"homepage": "https://example.org"}}
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertEqual(
            checker.last_url_evaluations[0]["reason_code"],
            "https_without_http_redirect",
        )

    @patch("basejump.assessor.http_url_live_check.requests.head")
    @patch("basejump.assessor.http_url_live_check.requests.get")
    def test_evaluate_encrypted_uri_passes_https_when_http_probe_fails(
        self, mock_get, mock_head
    ) -> None:
        import requests as req_lib

        mock_head.side_effect = req_lib.ConnectionError("Connection refused")
        mock_get.side_effect = req_lib.ConnectionError("Connection refused")

        evaluation = evaluate_encrypted_uri("https://secure-only.example.org")

        self.assertTrue(evaluation["secure"])
        self.assertEqual(evaluation["reason_code"], "direct_https")


if __name__ == "__main__":
    unittest.main()
