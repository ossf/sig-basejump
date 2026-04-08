"""Tests for OSPS-QA-05.02 binary artifact detection behavior."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Ensure `checks` package imports resolve as expected by existing code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.osps_qa_05_02 import OspsQa0502Check


class Qa0502BinaryArtifactTests(unittest.TestCase):
    """Coverage for QA-05.02 binary artifact heuristics."""

    def test_passes_for_documentation_pdf_in_docs(self) -> None:
        """Validate docs PDF does not fail QA-05.02.

        Short description:
            Ensures documentation binaries in docs/ are treated as allowed context.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0502Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "repo_tree": {
                    "tree": [
                        {
                            "type": "blob",
                            "path": "docs/security-guide.pdf",
                            "size": 250000,
                        }
                    ]
                }
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_binary_artifact_evaluation["problematic_count"], 0
        )

    def test_fails_for_root_level_binary_archive(self) -> None:
        """Validate root binary archive still fails QA-05.02.

        Short description:
            Ensures clearly unreviewable binary artifacts remain non-compliant.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0502Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "repo_tree": {
                    "tree": [
                        {
                            "type": "blob",
                            "path": "release-assets/build.zip",
                            "size": 800000,
                        }
                    ]
                }
            }
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertGreater(
            checker.last_binary_artifact_evaluation["problematic_count"], 0
        )

    def test_passes_for_large_doc_img_png(self) -> None:
        """Validate large documentation image in doc/img does not fail QA-05.02.

        Short description:
            Ensures documentation screenshots under doc/img/ are not treated as
            unreviewable binary artifacts.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0502Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "repo_tree": {
                    "tree": [
                        {
                            "type": "blob",
                            "path": "doc/img/fractal_screenshot.png",
                            "size": 350000,
                        }
                    ]
                }
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_binary_artifact_evaluation["problematic_count"], 0
        )

    def test_fails_for_binary_library_under_tests_directory(self) -> None:
        """Validate path no longer exempts unreviewable binary artifacts.

        Short description:
            Ensures binary libraries fail regardless of whether they are under tests/.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0502Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "repo_tree": {
                    "tree": [
                        {
                            "type": "blob",
                            "path": "tests/fixtures/native/libcrypto.so",
                            "size": 900000,
                        }
                    ]
                }
            }
        )

        result = checker.check(context)

        self.assertFalse(result)
        self.assertEqual(
            checker.last_binary_artifact_evaluation["problematic_examples"],
            ["tests/fixtures/native/libcrypto.so"],
        )

    def test_passes_for_audio_asset_exception(self) -> None:
        """Validate common audio asset exception remains allowed.

        Short description:
            Ensures media assets like .mp3 are treated as expected binary exceptions.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy: unittest runner
        """
        checker = OspsQa0502Check()
        context = RepositoryAssessmentInput(
            repo_data={
                "repo_tree": {
                    "tree": [
                        {
                            "type": "blob",
                            "path": "assets/intro-theme.mp3",
                            "size": 1800000,
                        }
                    ]
                }
            }
        )

        result = checker.check(context)

        self.assertTrue(result)
        self.assertEqual(
            checker.last_binary_artifact_evaluation["allowed_doc_binary_count"], 1
        )


if __name__ == "__main__":
    unittest.main()
