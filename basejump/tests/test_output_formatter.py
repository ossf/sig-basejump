"""Tests for output_formatter module."""

import json
import tempfile
import unittest
from pathlib import Path

from basejump.assessor.output_formatter import (
    AssessmentOutput,
    CheckResult,
    append_results_jsonl_row,
    create_repo_data_summary,
    format_results,
    format_results_jsonl_line,
    format_results_payload,
)


def _make_output(results: list[CheckResult] | None = None) -> AssessmentOutput:
    """Build a minimal AssessmentOutput for testing."""
    if results is None:
        results = [
            CheckResult(
                requirement_id="OSPS-QA-01.01",
                result="pass",
                maturity_level="Maturity Level 1",
                category="QA",
                control_id="QA-01",
                requirement_text="Repo is public",
                data_sources=("github",),
                reason="Passed",
                execution_time_ms=12.5,
            ),
            CheckResult(
                requirement_id="OSPS-QA-01.02",
                result="fail",
                maturity_level="Maturity Level 1",
                category="QA",
                control_id="QA-01",
                reason="Not public history",
                error_message="missing history",
            ),
        ]
    return AssessmentOutput(
        repository="owner/repo",
        scan_id="test-scan-id",
        started_at="2026-01-01T00:00:00Z",
        completed_at="2026-01-01T00:01:00Z",
        results=results,
    )


class FormatResultsPayloadTests(unittest.TestCase):
    """Tests for format_results_payload."""

    def test_payload_has_summary_and_detailed_results(self) -> None:
        """Payload contains summary stats and detailed_results list."""
        output = _make_output()
        payload = format_results_payload(output)

        self.assertEqual(payload["repository"], "owner/repo")
        self.assertEqual(payload["scan_id"], "test-scan-id")
        self.assertEqual(payload["summary"]["total"], 2)
        self.assertEqual(payload["summary"]["passed"], 1)
        self.assertEqual(payload["summary"]["failed"], 1)
        self.assertEqual(len(payload["detailed_results"]), 2)

    def test_pass_rate_calculation(self) -> None:
        """Pass rate is calculated correctly from results."""
        output = _make_output()
        payload = format_results_payload(output)
        self.assertEqual(payload["summary"]["pass_rate"], 50.0)

    def test_empty_results_produce_zero_pass_rate(self) -> None:
        """Empty results list produces 0% pass rate without division error."""
        output = _make_output(results=[])
        payload = format_results_payload(output)
        self.assertEqual(payload["summary"]["pass_rate"], 0.0)
        self.assertEqual(payload["summary"]["total"], 0)

    def test_detailed_result_includes_reason_and_error(self) -> None:
        """Detailed results include reason and error_message when present."""
        output = _make_output()
        payload = format_results_payload(output)
        fail_result = payload["detailed_results"][1]
        self.assertEqual(fail_result["reason"], "Not public history")
        self.assertEqual(fail_result["error_message"], "missing history")

    def test_repo_data_summary_included_when_present(self) -> None:
        """repo_data_summary key appears only when set."""
        output = _make_output()
        output.repo_data_summary = {"owner": "test"}
        payload = format_results_payload(output)
        self.assertEqual(payload["repo_data_summary"]["owner"], "test")

    def test_repo_data_summary_absent_when_none(self) -> None:
        """repo_data_summary key is absent when None."""
        output = _make_output()
        payload = format_results_payload(output)
        self.assertNotIn("repo_data_summary", payload)


class FormatResultsTests(unittest.TestCase):
    """Tests for format_results (JSON string output)."""

    def test_returns_valid_json(self) -> None:
        """format_results returns parseable JSON."""
        output = _make_output()
        result = format_results(output)
        parsed = json.loads(result)
        self.assertIn("summary", parsed)

    def test_json_is_indented(self) -> None:
        """Output is pretty-printed with indentation."""
        output = _make_output()
        result = format_results(output)
        self.assertIn("\n  ", result)


class FormatResultsJsonlLineTests(unittest.TestCase):
    """Tests for format_results_jsonl_line."""

    def test_returns_single_line(self) -> None:
        """JSONL line has no embedded newlines."""
        output = _make_output()
        line = format_results_jsonl_line(output)
        self.assertNotIn("\n", line)

    def test_returns_valid_json(self) -> None:
        """JSONL line is parseable JSON."""
        output = _make_output()
        line = format_results_jsonl_line(output)
        parsed = json.loads(line)
        self.assertEqual(parsed["repository"], "owner/repo")


class AppendResultsJsonlRowTests(unittest.TestCase):
    """Tests for append_results_jsonl_row."""

    def test_appends_line_to_file(self) -> None:
        """Row is appended as a single line to the output file."""
        output = _make_output()
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "scans.jsonl"
            append_results_jsonl_row(output, path)
            append_results_jsonl_row(output, path)

            lines = path.read_text().strip().split("\n")
            self.assertEqual(len(lines), 2)
            parsed = json.loads(lines[0])
            self.assertEqual(parsed["repository"], "owner/repo")


class CreateRepoDataSummaryTests(unittest.TestCase):
    """Tests for create_repo_data_summary."""

    def test_returns_none_for_empty_data(self) -> None:
        """None input returns None summary."""
        self.assertIsNone(create_repo_data_summary(None))
        self.assertIsNone(create_repo_data_summary({}))

    def test_returns_availability_flags(self) -> None:
        """Summary includes boolean data_available flags."""
        repo_data = {
            "owner": "test",
            "repo": "repo",
            "url": "https://github.com/test/repo",
            "community_profile": {"some": "data"},
            "repo_metadata": None,
            "releases": [{"tag": "v1"}],
            "workflows": [],
        }
        summary = create_repo_data_summary(repo_data)
        self.assertTrue(summary["data_available"]["community_profile"])
        self.assertFalse(summary["data_available"]["repo_metadata"])
        self.assertEqual(summary["releases_count"], 1)
        self.assertFalse(summary["data_available"]["workflows"])
