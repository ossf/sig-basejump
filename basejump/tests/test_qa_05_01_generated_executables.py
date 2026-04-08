"""Tests for OSPS-QA-05.01 generated executable artifact detection."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure `checks` package imports resolve as expected by existing code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_qa_05_01 import OspsQa0501Check


class Qa0501GeneratedExecutableTests(unittest.TestCase):
    """Coverage for QA-05.01 generated executable artifact heuristics."""

    def test_passes_when_no_generated_executables_present(self) -> None:
        """Validate pass for source-only repository content.

        Short description:
            Ensures typical source/documentation files do not trigger QA-05.01 failures.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0501Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "repo_tree": {
                    "tree": [
                        {"type": "blob", "path": "src/main.py"},
                        {"type": "blob", "path": "docs/architecture.md"},
                    ]
                }
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_generated_executable_evaluation["flagged_count"], 0
        )

    def test_fails_for_generated_executable_artifact(self) -> None:
        """Validate fail when an executable artifact exists in VCS.

        Short description:
            Ensures direct executable outputs like .exe are flagged as non-compliant.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0501Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "repo_tree": {
                    "tree": [
                        {"type": "blob", "path": "dist/my_tool.exe"},
                    ]
                }
            }
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertEqual(
            checker.last_generated_executable_evaluation["flagged_examples"],
            ["dist/my_tool.exe"],
        )

    def test_fails_for_executable_in_test_fixtures_directory(self) -> None:
        """Validate no blanket fixture exclusion for generated executable artifacts.

        Short description:
            Ensures generated executable files are flagged even under tests/fixtures.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0501Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "repo_tree": {
                    "tree": [
                        {"type": "blob", "path": "tests/fixtures/tooling/libnative.so"},
                    ]
                }
            }
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertGreater(
            checker.last_generated_executable_evaluation["flagged_count"],
            0,
        )

    def test_returns_none_when_tree_unavailable(self) -> None:
        """Validate unknown result when tree metadata is unavailable.

        Short description:
            Ensures missing repository tree data returns None instead of hard fail.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0501Check()
        context = RepositoryAssessmentInput(
            repo_data={"repo_metadata": {"name": "repo"}}
        )

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertTrue(
            checker.last_generated_executable_evaluation["insufficient_tree_data"]
        )


if __name__ == "__main__":
    unittest.main()
