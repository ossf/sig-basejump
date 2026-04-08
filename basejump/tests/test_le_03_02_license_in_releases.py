"""Tests for OSPS-LE-03.02 license inclusion in releases behavior."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure `checks` package imports resolve as expected by existing code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_le_03_02 import OspsLe0302Check


class Le0302LicenseInReleasesTests(unittest.TestCase):
    """Coverage for LE-03.02 release-license heuristics."""

    def test_returns_none_when_files_and_releases_unavailable(self) -> None:
        """Validate unknown result when no license or release metadata is available.

        Short description:
            Ensures missing files and releases data returns None.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0302Check()
        context = RepositoryAssessmentInput(repo_data={})

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertTrue(checker.last_release_license_evaluation["insufficient_data"])

    def test_passes_when_repo_license_exists_with_releases(self) -> None:
        """Validate pass when repo LICENSE exists and releases are present.

        Short description:
            Treats repository LICENSE as included in source archives.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0302Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {"license": {"name": "MIT License"}},
                "releases": [{"assets": []}],
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertTrue(checker.last_release_license_evaluation["has_repo_license"])

    def test_passes_when_release_asset_contains_license_filename(self) -> None:
        """Validate pass when release assets include a license file.

        Short description:
            Accepts LICENSE-like asset names as explicit release-side license evidence.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0302Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {},
                "releases": [
                    {
                        "assets": [
                            {"name": "my-tool-linux.tar.gz"},
                            {"name": "LICENSE.txt"},
                        ]
                    }
                ],
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_release_license_evaluation["matched_release_asset"],
            "LICENSE.txt",
        )

    def test_fails_when_releases_exist_without_license_evidence(self) -> None:
        """Validate fail when releases exist without license signals.

        Short description:
            Ensures non-empty releases require repo/license-side evidence.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0302Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {},
                "releases": [
                    {
                        "assets": [
                            {"name": "my-tool-linux.tar.gz"},
                            {"name": "my-tool-windows.zip"},
                        ]
                    }
                ],
            }
        )

        result = checker.check(context)

        self.assertFalse(result)

    def test_passes_when_no_releases_exist(self) -> None:
        """Validate N/A pass when no releases are present.

        Short description:
            Treats absent releases as non-applicable for LE-03.02.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsLe0302Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "files": {},
                "releases": [],
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(checker.last_release_license_evaluation["release_count"], 0)


if __name__ == "__main__":
    unittest.main()
