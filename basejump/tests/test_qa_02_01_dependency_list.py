"""Tests for OSPS-QA-02.01 dependency list detection behavior."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure `checks` package imports resolve as expected by existing code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_qa_02_01 import OspsQa0201Check


class Qa0201DependencyListTests(unittest.TestCase):
    """Coverage for QA-02.01 dependency list heuristics."""

    def test_returns_none_when_languages_unavailable(self) -> None:
        """Validate unknown result when language metadata is unavailable.

        Short description:
            Ensures no-language context returns None rather than pass/fail guess.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0201Check()
        context = RepositoryAssessmentInput(repo_data={})

        result = checker.check(context)

        self.assertIsNone(result)
        self.assertTrue(checker.last_dependency_list_evaluation["insufficient_data"])

    def test_passes_when_python_dependency_file_exists(self) -> None:
        """Validate pass for Python repo with dependency file.

        Short description:
            Ensures requirement is satisfied when language-matching file exists.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0201Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "languages": {"Python": 1000},
                "repo_tree": {
                    "tree": [
                        {"type": "blob", "path": "requirements.txt"},
                    ]
                },
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_dependency_list_evaluation["satisfied_languages"],
            ["Python"],
        )

    def test_fails_when_supported_language_lacks_dependency_file(self) -> None:
        """Validate fail when required language has no dependency list evidence.

        Short description:
            Ensures QA-02.01 fails when a supported language has missing manifest.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0201Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "languages": {"Python": 1000},
                "repo_tree": {
                    "tree": [
                        {"type": "blob", "path": "src/app.py"},
                    ]
                },
            }
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertIn(
            "Python",
            checker.last_dependency_list_evaluation["missing_languages"],
        )

    def test_fails_when_only_one_of_two_supported_languages_has_manifest(self) -> None:
        """Validate multi-language fail when one required language is missing.

        Short description:
            Ensures requirement is enforced per supported significant language.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0201Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "languages": {"Python": 700, "JavaScript": 300},
                "repo_tree": {
                    "tree": [
                        {"type": "blob", "path": "package.json"},
                    ]
                },
            }
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertIn(
            "Python",
            checker.last_dependency_list_evaluation["missing_languages"],
        )
        self.assertIn(
            "JavaScript",
            checker.last_dependency_list_evaluation["satisfied_languages"],
        )

    def test_passes_for_languages_without_standard_dependency_management(self) -> None:
        """Validate N/A pass for languages without standard dependency list files.

        Short description:
            Ensures non-package-managed languages do not force false failures.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0201Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "languages": {"C": 1000},
                "repo_tree": {
                    "tree": [
                        {"type": "blob", "path": "src/main.c"},
                    ]
                },
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_dependency_list_evaluation["required_languages"], []
        )


if __name__ == "__main__":
    unittest.main()
