"""Tests for results_builder module."""

import unittest

from basejump.assessor.output_formatter import CheckResult
from basejump.assessor.results_builder import build_result_summary
from basejump.assessor.scope import TOTAL_M1_REQUIREMENTS


def _make_result(req_id: str, result: str, **kwargs) -> CheckResult:
    """Build a minimal CheckResult for testing."""
    return CheckResult(
        requirement_id=req_id,
        result=result,
        maturity_level="Maturity Level 1",
        category="QA",
        control_id="QA-01",
        **kwargs,
    )


class BuildResultSummaryTests(unittest.TestCase):
    """Tests for build_result_summary."""

    def test_counts_pass_fail_skip_error(self) -> None:
        """Summary correctly tallies each result type."""
        results = [
            _make_result("A", "pass"),
            _make_result("B", "fail", reason="bad"),
            _make_result("C", "skip"),
            _make_result("D", "error", error_message="boom"),
        ]
        summary = build_result_summary(results)

        self.assertEqual(summary["passed"], 1)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["skipped"], 1)
        self.assertEqual(summary["errors"], 1)
        self.assertEqual(summary["evaluated"], 4)

    def test_pass_rate_calculation(self) -> None:
        """Pass rate is percentage of passed out of evaluated."""
        results = [
            _make_result("A", "pass"),
            _make_result("B", "pass"),
            _make_result("C", "fail", reason="nope"),
            _make_result("D", "pass"),
        ]
        summary = build_result_summary(results)
        self.assertEqual(summary["pass_rate_pct"], 75.0)

    def test_empty_results(self) -> None:
        """Empty results produce zero counts without errors."""
        summary = build_result_summary([])
        self.assertEqual(summary["evaluated"], 0)
        self.assertEqual(summary["pass_rate_pct"], 0.0)
        self.assertEqual(summary["failures"], [])

    def test_baseline_total_matches_scope(self) -> None:
        """Summary baseline_total reflects TOTAL_M1_REQUIREMENTS constant."""
        summary = build_result_summary([])
        self.assertEqual(summary["baseline_total"], TOTAL_M1_REQUIREMENTS)

    def test_failures_list_includes_fail_and_error(self) -> None:
        """Failures list captures both fail and error results."""
        results = [
            _make_result("A", "pass"),
            _make_result("B", "fail", reason="missing file"),
            _make_result("C", "error", error_message="timeout"),
        ]
        summary = build_result_summary(results)
        failures = summary["failures"]

        self.assertEqual(len(failures), 2)
        self.assertEqual(failures[0]["requirement_id"], "B")
        self.assertEqual(failures[0]["reason"], "missing file")
        self.assertEqual(failures[1]["requirement_id"], "C")
        self.assertEqual(failures[1]["reason"], "timeout")

    def test_failure_reason_falls_back_to_default(self) -> None:
        """Failure reason defaults when both reason and error_message are None."""
        results = [_make_result("A", "fail")]
        summary = build_result_summary(results)
        self.assertEqual(summary["failures"][0]["reason"], "No reason available.")
