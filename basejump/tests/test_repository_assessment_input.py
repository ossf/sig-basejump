"""Tests for RepositoryAssessmentInput."""

import unittest

from basejump.basejump_checks.repository_assessment_input import (
    RepositoryAssessmentInput,
)


class RepositoryAssessmentInputTests(unittest.TestCase):
    """Tests for RepositoryAssessmentInput properties and has_data."""

    def test_has_data_true_when_repo_data_present(self) -> None:
        """has_data returns True when repo_data is a dict."""
        ctx = RepositoryAssessmentInput(repo_data={"owner": "test"})
        self.assertTrue(ctx.has_data())

    def test_has_data_false_when_none(self) -> None:
        """has_data returns False when repo_data is None."""
        ctx = RepositoryAssessmentInput(repo_data=None)
        self.assertFalse(ctx.has_data())

    def test_properties_return_sections(self) -> None:
        """Properties return their corresponding repo_data sections."""
        ctx = RepositoryAssessmentInput(
            repo_data={
                "files": {"readme": "content"},
                "repo_metadata": {"visibility": "public"},
                "languages": {"Python": 1000},
                "releases": [{"tag": "v1"}],
                "workflows": [{"name": "ci.yml"}],
            }
        )
        self.assertEqual(ctx.files, {"readme": "content"})
        self.assertEqual(ctx.repo_metadata["visibility"], "public")
        self.assertEqual(ctx.languages["Python"], 1000)
        self.assertEqual(len(ctx.releases), 1)
        self.assertEqual(len(ctx.workflows), 1)

    def test_properties_return_defaults_when_missing(self) -> None:
        """Properties return safe defaults when repo_data has no matching key."""
        ctx = RepositoryAssessmentInput(repo_data={})
        self.assertEqual(ctx.files, {})
        self.assertIsNone(ctx.repo_metadata)
        self.assertIsNone(ctx.languages)
        self.assertIsNone(ctx.releases)
        self.assertEqual(ctx.workflows, [])

    def test_properties_return_defaults_when_none(self) -> None:
        """Properties return safe defaults when repo_data is None."""
        ctx = RepositoryAssessmentInput(repo_data=None)
        self.assertEqual(ctx.files, {})
        self.assertIsNone(ctx.repo_metadata)
        self.assertEqual(ctx.workflows, [])
