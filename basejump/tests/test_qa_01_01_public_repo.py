"""Tests for OSPS-QA-01.01 public repository visibility behavior."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure `checks` package imports resolve as expected by existing code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_qa_01_01 import OspsQa0101Check


class Qa0101PublicRepoTests(unittest.TestCase):
    """Coverage for QA-01.01 public repository visibility heuristics."""

    def test_returns_none_when_repo_metadata_missing(self) -> None:
        """Validate unknown result when repository metadata is unavailable.

        Short description:
            Ensures missing metadata does not produce a guessed pass/fail outcome.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0101Check()
        context = RepositoryAssessmentInput(repo_data={})

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertTrue(checker.last_public_repo_evaluation["insufficient_data"])

    def test_passes_when_repo_is_public_by_private_flag(self) -> None:
        """Validate pass when API metadata explicitly marks repo as non-private.

        Short description:
            Uses GitHub `private=False` as evidence for public repository readability.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0101Check()
        context = RepositoryAssessmentInput(
            repo_data={"repo_metadata": {"private": False}}
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(checker.last_public_repo_evaluation["is_public_repo"], True)

    def test_fails_when_repo_is_private(self) -> None:
        """Validate fail when repository metadata marks visibility private.

        Short description:
            Ensures private repositories fail QA-01.01 public repository requirement.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0101Check()
        context = RepositoryAssessmentInput(
            repo_data={"repo_metadata": {"private": True}}
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertEqual(checker.last_public_repo_evaluation["is_public_repo"], False)

    def test_passes_when_visibility_field_is_public(self) -> None:
        """Validate pass when visibility field explicitly indicates public.

        Short description:
            Supports API payloads where visibility is represented by string field.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0101Check()
        context = RepositoryAssessmentInput(
            repo_data={"repo_metadata": {"visibility": "public"}}
        )

        result = checker.check(context)

        self.assertTrue(result)


if __name__ == "__main__":
    unittest.main()
