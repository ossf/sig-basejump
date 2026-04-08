"""Refactor guard tests for assessor module extraction.

Short description:
    Verifies critical behaviors that should remain stable while moving assessor
    concerns across modules.

Inputs:
    - None
Outputs:
    - unittest assertions
CalledBy:
    - pytest
"""

from __future__ import annotations

import sys
import tempfile
import unittest
import builtins
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import main as launcher
from basejump import basejump_assessor
from basejump.assessor.wizard import DEFAULT_SINGLE_REPO, run_interactive_wizard
from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.assessment_check_base import AssessmentCheckBase
from basejump.assessor.config import DEFAULT_JSONL_OUTPUT_PATH, DEFAULT_REPOS_FILE_PATH


class _DummyChecker(AssessmentCheckBase):
    """Simple checker stub used by reasoning tests."""

    def __init__(self, requirement_id: str, description: str = "dummy") -> None:
        """Initialize checker stub.

        Short description:
            Stores minimal attributes used by `build_reason`.

        Inputs:
            - requirement_id: Requirement identifier to emulate
            - description: Human description string
        Outputs:
            - None
        CalledBy:
            - _DummyChecker() in this module
        """
        self.requirement_id = requirement_id
        self.description = description
        self.data_sources_required = ("github",)
        self.last_readme_evaluation: dict[str, object] = {}


class LauncherGuardTests(unittest.TestCase):
    """Guards for top-level launcher behavior."""

    def test_main_launcher_delegates_to_assessor(self) -> None:
        """Ensure root `main.py` forwards execution to assessor entrypoint.

        Short description:
            Protects the obvious run path promised to collaborators.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        with patch("main.run_basejump_assessor", return_value=7) as mock_delegate:
            result = launcher.main()

        self.assertEqual(result, 7)
        mock_delegate.assert_called_once_with()


class AssessorModeGuardTests(unittest.TestCase):
    """Guards for assessor mode-selection behavior."""

    def test_repo_argument_implies_automated_mode(self) -> None:
        """Ensure passing --repo runs automated scan via run_auto_only_scan."""
        args = type("Args", (), {"repo": "apache/arrow"})()
        parser_mock = type("Parser", (), {"parse_args": lambda self: args})()

        with (
            patch(
                "basejump.basejump_assessor.create_argument_parser",
                return_value=parser_mock,
            ),
            patch("basejump.basejump_assessor.print_program_banner"),
            patch(
                "basejump.basejump_assessor.run_auto_only_scan", return_value=0
            ) as mock_auto_scan,
        ):
            exit_code = basejump_assessor.main()

        self.assertEqual(exit_code, 0)
        mock_auto_scan.assert_called_once()
        call_kwargs = mock_auto_scan.call_args.kwargs
        self.assertEqual(call_kwargs["args"].repo, "apache/arrow")
        self.assertIn("Maturity Level 1", call_kwargs["requirements_by_level"])

    def test_keyboard_interrupt_returns_130(self) -> None:
        """Ensure Ctrl-C during scan returns exit code 130."""
        args = type("Args", (), {"repo": "apache/arrow", "repos_file": None})()
        parser_mock = type("Parser", (), {"parse_args": lambda self: args})()

        with (
            patch(
                "basejump.basejump_assessor.create_argument_parser",
                return_value=parser_mock,
            ),
            patch("basejump.basejump_assessor.print_program_banner"),
            patch(
                "basejump.basejump_assessor.run_auto_only_scan",
                side_effect=KeyboardInterrupt,
            ),
        ):
            exit_code = basejump_assessor.main()

        self.assertEqual(exit_code, 130)


class ReasoningGuardTests(unittest.TestCase):
    """Guards for check build_reason behavior."""

    def test_build_reason_generic_pass_includes_description(self) -> None:
        """Validate base class build_reason includes description for pass.

        Short description:
            Confirms generic pass messaging from base class is informative.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        checker = _DummyChecker("OSPS-XX-00.00", "some check description")
        context = RepositoryAssessmentInput(repo_data={})

        reason = checker.build_reason(context, True)

        self.assertIn("Passed because check condition evaluated to true", reason)
        self.assertIn("some check description", reason)

    def test_build_reason_generic_skip_mentions_sources(self) -> None:
        """Validate fallback skip reason still includes required data sources.

        Short description:
            Confirms generic skip messaging remains informative.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        checker = _DummyChecker("OSPS-XX-00.00", "unknown check")
        context = RepositoryAssessmentInput(repo_data={})

        reason = checker.build_reason(context, None)

        self.assertIn("Skipped because required data was unavailable", reason)
        self.assertIn("sources: github", reason)


class OutputPathGuardTests(unittest.TestCase):
    """Guards for configured output-path defaults."""

    def test_default_jsonl_output_path_points_to_basejump_outputs(self) -> None:
        """Ensure default JSONL output path resolves under basejump/outputs.

        Short description:
            Confirms output writes remain in the package-level outputs directory.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        expected_path = Path(__file__).resolve().parents[1] / "outputs" / "scans.jsonl"
        self.assertEqual(DEFAULT_JSONL_OUTPUT_PATH.resolve(), expected_path.resolve())


class WizardDefaultRepoGuardTests(unittest.TestCase):
    """Guards for wizard single-repository default input behavior."""

    def test_wizard_single_repo_defaults_to_google_jsonnet_on_blank(self) -> None:
        """Ensure blank single-repo wizard input defaults to google/jsonnet.

        Short description:
            Protects the requested quick-start default for single-repository scans.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        with (
            patch("basejump.assessor.wizard.print_program_banner"),
            patch("builtins.input", side_effect=["1", ""]),
        ):
            args, should_exit = run_interactive_wizard()

        self.assertFalse(should_exit)
        self.assertEqual(args.repo, DEFAULT_SINGLE_REPO)
        self.assertFalse(hasattr(args, "scan_scope"))

    def test_wizard_single_repo_uses_explicit_value_when_provided(self) -> None:
        """Ensure explicit single-repo wizard input still overrides default.

        Short description:
            Confirms default behavior does not replace valid user-provided repos.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        with (
            patch("basejump.assessor.wizard.print_program_banner"),
            patch("builtins.input", side_effect=["1", "apache/arrow"]),
        ):
            args, should_exit = run_interactive_wizard()

        self.assertFalse(should_exit)
        self.assertEqual(args.repo, "apache/arrow")

    def test_wizard_batch_mode_defaults_to_inputs_repo_file_when_available(
        self,
    ) -> None:
        """Ensure batch wizard mode selects the default repos file from inputs.

        Short description:
            Confirms mode-2 defaults target the relocated repos list under `inputs/`.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        expected_repos_file = DEFAULT_REPOS_FILE_PATH
        self.assertTrue(expected_repos_file.exists())

        with (
            patch("basejump.assessor.wizard.print_program_banner"),
            patch("builtins.input", side_effect=["2"]),
        ):
            args, should_exit = run_interactive_wizard()

        self.assertFalse(should_exit)
        self.assertFalse(hasattr(args, "scan_all"))
        self.assertEqual(args.repos_file, str(expected_repos_file))

    def test_wizard_batch_mode_exits_when_configured_repos_file_missing(self) -> None:
        """Ensure batch wizard exits when configured repos file is missing.

        Short description:
            Confirms mode-2 flow uses configured path only and does not prompt for
            an alternate repos file.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        missing_file = Path(__file__).resolve().parents[1] / "inputs" / "missing.json"

        with (
            patch("basejump.assessor.wizard.print_program_banner"),
            patch("basejump.assessor.wizard.DEFAULT_REPOS_FILE_PATH", missing_file),
            patch("builtins.input", side_effect=["2"]),
        ):
            args, should_exit = run_interactive_wizard()

        self.assertTrue(should_exit)
        self.assertFalse(hasattr(args, "scan_all"))
        self.assertEqual(args.repos_file, str(missing_file))


class RepoFileLoaderGuards(unittest.TestCase):
    """Guards for repository target file parsing behavior."""

    def test_load_repos_from_yaml_packages_key(self) -> None:
        """Ensure loader supports package-list YAML shape used by default input.

        Short description:
            Validates top-level `packages` lists are parsed and normalized into
            scan targets using each entry's URL field.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        yaml_payload = (
            "packages:\n"
            "  - repo_name: netdata\n"
            "    url: https://github.com/netdata/netdata\n"
            "  - repo_name: gobuster\n"
            "    url: https://github.com/OJ/gobuster\n"
        )

        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as handle:
            handle.write(yaml_payload)
            repos_file = Path(handle.name)

        try:
            entries = basejump_assessor._load_repos_from_file(str(repos_file))
        finally:
            repos_file.unlink(missing_ok=True)

        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["url"], "https://github.com/netdata/netdata")
        self.assertEqual(entries[1]["url"], "https://github.com/OJ/gobuster")

    def test_load_repos_from_yaml_packages_skips_entries_without_repo_url(self) -> None:
        """Ensure package-list parsing ignores entries lacking scanable URLs.

        Short description:
            Confirms malformed package entries are filtered out during
            normalization rather than causing scan-time failures.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        yaml_payload = (
            "packages:\n"
            "  - repo_name: missing-url\n"
            "  - repository: https://github.com/example/valid\n"
        )

        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as handle:
            handle.write(yaml_payload)
            repos_file = Path(handle.name)

        try:
            entries = basejump_assessor._load_repos_from_file(str(repos_file))
        finally:
            repos_file.unlink(missing_ok=True)

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["url"], "https://github.com/example/valid")

    def test_load_repos_from_json_does_not_require_pyyaml(self) -> None:
        """Ensure JSON repos files parse even when PyYAML is unavailable.

        Short description:
            Guards against import-time failures when yaml is not installed but
            JSON repos input is provided.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        json_payload = '[{"url": "https://github.com/example/repo"}]\n'

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write(json_payload)
            repos_file = Path(handle.name)

        original_import = builtins.__import__

        def import_block_yaml(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "yaml":
                raise ModuleNotFoundError("No module named 'yaml'")
            return original_import(name, globals, locals, fromlist, level)

        try:
            with patch("builtins.__import__", side_effect=import_block_yaml):
                entries = basejump_assessor._load_repos_from_file(str(repos_file))
        finally:
            repos_file.unlink(missing_ok=True)

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["url"], "https://github.com/example/repo")

    def test_load_repos_from_yaml_raises_helpful_error_without_pyyaml(self) -> None:
        """Ensure YAML repos files raise actionable guidance when PyYAML is missing.

        Short description:
            Confirms dependency errors include install instructions for PyYAML.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """
        yaml_payload = "packages:\n  - url: https://github.com/example/repo\n"

        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as handle:
            handle.write(yaml_payload)
            repos_file = Path(handle.name)

        original_import = builtins.__import__

        def import_block_yaml(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "yaml":
                raise ModuleNotFoundError("No module named 'yaml'")
            return original_import(name, globals, locals, fromlist, level)

        try:
            with patch("builtins.__import__", side_effect=import_block_yaml):
                with self.assertRaises(ModuleNotFoundError) as context:
                    basejump_assessor._load_repos_from_file(str(repos_file))
        finally:
            repos_file.unlink(missing_ok=True)

        self.assertIn("pip install pyyaml", str(context.exception))


if __name__ == "__main__":
    unittest.main()
