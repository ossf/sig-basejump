"""Tests for OSPS-LE-03.01 source-license detection behavior."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure `checks` package imports resolve as expected by existing code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_le_03_01 import OspsLe0301Check


class Le0301SourceLicenseTests(unittest.TestCase):
    """Coverage for LE-03.01 source-license heuristics."""

    def test_returns_none_when_files_metadata_missing(self) -> None:
        """Validate unknown result when files metadata is unavailable.

        Short description:
            Ensures missing files section returns None rather than guessed pass/fail.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0301Check()
        context = RepositoryAssessmentInput(repo_data={})

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertTrue(checker.last_source_license_evaluation["insufficient_data"])

    def test_passes_when_license_metadata_exists(self) -> None:
        """Validate pass when normalized files metadata includes a license entry.

        Short description:
            Accepts GitHub community-profile license signal as LE-03.01 evidence.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0301Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {
                    "license": {"name": "Apache-2.0"},
                }
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertTrue(checker.last_source_license_evaluation["has_repo_license"])

    def test_fails_when_files_metadata_present_but_license_missing(self) -> None:
        """Validate fail when files metadata exists without license signal.

        Short description:
            Ensures LE-03.01 fails when source-license evidence is absent.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0301Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {
                    "readme": {"name": "README.md"},
                    "license": None,
                }
            }
        )

        result = checker.check(context)

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
