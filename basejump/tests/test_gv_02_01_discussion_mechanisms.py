"""Tests for OSPS-GV-02.01 public discussion mechanism checks."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure local package imports resolve the same way as existing tests.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_gv_02_01 import OspsGv0201Check


class Gv0201CheckTests(unittest.TestCase):
    """Tests for OSPS-GV-02.01 metadata and mechanism evaluation behavior."""

    def test_returns_none_when_repo_metadata_missing(self) -> None:
        """Validate unknown result when repository metadata is unavailable.

        Short description:
            Confirms missing metadata returns None and records an unavailable reason.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsGv0201Check()
        context = RepositoryAssessmentInput(repo_data={})

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertEqual(
            checker.last_discussion_evaluation["reason_code"],
            "repo_metadata_unavailable",
        )

    def test_returns_none_when_repo_metadata_empty(self) -> None:
        """Validate unknown result when repository metadata payload is empty.

        Short description:
            Confirms empty metadata returns None and records a data-quality reason.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsGv0201Check()
        context = RepositoryAssessmentInput(repo_data={"repo_metadata": {}})

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertEqual(
            checker.last_discussion_evaluation["reason_code"], "repo_metadata_empty"
        )

    def test_returns_true_when_any_discussion_mechanism_enabled(self) -> None:
        """Validate pass result when issues or discussions are enabled.

        Short description:
            Confirms one enabled mechanism satisfies the requirement.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsGv0201Check()
        context = RepositoryAssessmentInput(
            repo_data={"repo_metadata": {"has_issues": False, "has_discussions": True}}
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_discussion_evaluation["reason_code"],
            "discussion_mechanism_enabled",
        )

    def test_returns_false_when_no_discussion_mechanisms_enabled(self) -> None:
        """Validate fail result when both issue and discussion mechanisms are disabled.

        Short description:
            Confirms explicit False when neither mechanism is available.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsGv0201Check()
        context = RepositoryAssessmentInput(
            repo_data={"repo_metadata": {"has_issues": False, "has_discussions": False}}
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertEqual(
            checker.last_discussion_evaluation["reason_code"],
            "no_discussion_mechanism_detected",
        )


if __name__ == "__main__":
    unittest.main()
