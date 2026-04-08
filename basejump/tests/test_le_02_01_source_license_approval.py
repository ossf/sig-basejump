"""Tests for OSPS-LE-02.01 source-license approval behavior."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure `checks` package imports resolve as expected by existing code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_le_02_01 import OspsLe0201Check


class Le0201SourceLicenseApprovalTests(unittest.TestCase):
    """Coverage for LE-02.01 source-license approval heuristics."""

    def test_returns_none_when_files_data_missing(self) -> None:
        """Validate unknown result when files metadata is unavailable.

        Short description:
            Ensures no guessed pass/fail without source-license metadata.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0201Check()
        context = RepositoryAssessmentInput(repo_data={})

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertTrue(
            checker.last_source_license_approval_evaluation["insufficient_data"]
        )

    def test_passes_with_approved_license_key(self) -> None:
        """Validate pass when detected source license key is approved.

        Short description:
            Uses approved SPDX-style key value as LE-02.01 evidence.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0201Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {
                    "license": {"key": "apache-2.0"},
                }
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertTrue(
            checker.last_source_license_approval_evaluation["license_approved"]
        )

    def test_fails_with_unapproved_license_key(self) -> None:
        """Validate fail when detected source license key is unapproved.

        Short description:
            Ensures non-OSI/non-FSF key values fail LE-02.01.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0201Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {
                    "license": {"key": "proprietary"},
                }
            }
        )

        result = checker.check(context)

        self.assertFalse(result)

    def test_fails_when_files_present_without_license_signal(self) -> None:
        """Validate fail when files metadata exists but license signal is missing.

        Short description:
            Ensures LE-02.01 does not pass when source license is absent.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0201Check()
        context = RepositoryAssessmentInput(repo_data={"files": {}})

        result = checker.check(context)

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
