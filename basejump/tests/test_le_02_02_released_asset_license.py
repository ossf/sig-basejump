"""Tests for OSPS-LE-02.02 released-asset license behavior."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure `checks` package imports resolve as expected by existing code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_le_02_02 import OspsLe0202Check


class Le0202ReleasedAssetLicenseTests(unittest.TestCase):
    """Coverage for LE-02.02 released-asset license heuristics."""

    def test_returns_none_when_files_and_releases_unavailable(self) -> None:
        """Validate unknown result when no files and no releases metadata exist.

        Short description:
            Ensures missing metadata does not force pass/fail guess.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0202Check()
        context = RepositoryAssessmentInput(repo_data={})

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertTrue(
            checker.last_release_asset_license_evaluation["insufficient_data"]
        )

    def test_passes_when_releases_empty(self) -> None:
        """Validate N/A pass when releases metadata exists but release list is empty.

        Short description:
            Treats absent releases as non-applicable for released-asset license check.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0202Check()
        context = RepositoryAssessmentInput(repo_data={"files": {}, "releases": []})

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_release_asset_license_evaluation["release_count"], 0
        )

    def test_passes_with_approved_license_key(self) -> None:
        """Validate pass when repository license key is approved.

        Short description:
            Uses approved GitHub license key as evidence for released assets.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0202Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {"license": {"key": "mit"}},
                "releases": [{"assets": []}],
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertTrue(
            checker.last_release_asset_license_evaluation["license_approved"]
        )

    def test_fails_when_releases_exist_and_license_unapproved(self) -> None:
        """Validate fail when releases exist but license key is not approved.

        Short description:
            Ensures unapproved license key does not satisfy LE-02.02.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0202Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {"license": {"key": "proprietary"}},
                "releases": [{"assets": [{"name": "app-linux.tar.gz"}]}],
            }
        )

        result = checker.check(context)

        self.assertFalse(result)

    def test_returns_none_when_releases_missing_and_license_missing(self) -> None:
        """Validate unknown result when releases unavailable and no license signal.

        Short description:
            Prevents false fail when released-asset context cannot be established.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0202Check()
        context = RepositoryAssessmentInput(repo_data={"files": {}})

        result = checker.check(context)

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
