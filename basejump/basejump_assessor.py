"""
Security Baseline Assessment Tool

A command-line tool that automatically evaluates a repository
against the OSSF Security Baseline controls and requirements.
Only controls and requirements with automated checks are evaluated,
and results are based on those.

Inputs: None.
Outputs: Assessment results appended to outputs/scans.jsonl
"""

import json
import sys
import argparse
from pathlib import Path

from basejump.assessor.scope import M1_REQUIREMENTS_BY_LEVEL
from basejump.assessor.runners import run_auto_only_scan, run_batch_scan
from basejump.assessor.wizard import print_program_banner, run_interactive_wizard
from basejump.assessor.config import (
    DEFAULT_API_TIMEOUT_SECONDS,
    Colors,
)


def _load_repos_from_file(repos_file: str) -> list[dict]:
    """Load repository targets from a JSON or YAML file.

    Short description:
        Parses supported repos-file formats and normalizes entries into dicts with `url`.

    Inputs:
        - repos_file: Path to a JSON/YAML file containing repository entries
    Outputs:
        - List of normalized repository dictionaries with at least a `url` key
    CalledBy:
        - main
    """
    repos_path = Path(repos_file)
    suffix = repos_path.suffix.lower()
    with open(repos_path, "r", encoding="utf-8") as file_handle:
        if suffix in {".yaml", ".yml"}:
            try:
                import yaml
            except ModuleNotFoundError as exc:
                raise ModuleNotFoundError(
                    "PyYAML is required to parse YAML repo input files. "
                    "Install it with `pip install pyyaml`."
                ) from exc
            data = yaml.safe_load(file_handle)
        else:
            data = json.load(file_handle)

    if isinstance(data, dict):
        if isinstance(data.get("repos"), list):
            data = data["repos"]
        elif isinstance(data.get("repositories"), list):
            data = data["repositories"]
        elif isinstance(data.get("packages"), list):
            data = data["packages"]
        else:
            data = []

    normalized: list[dict] = []
    if not isinstance(data, list):
        return normalized

    for entry in data:
        if isinstance(entry, str):
            normalized.append({"url": entry})
            continue
        if not isinstance(entry, dict):
            continue
        url_value = entry.get("url") or entry.get("repo") or entry.get("repository")
        if not url_value:
            continue
        normalized.append({"url": str(url_value), **entry})

    return normalized


def create_argument_parser() -> argparse.ArgumentParser:

    parser = argparse.ArgumentParser(
        description="Project BaseJump - An OSSF Security Baseline Alignment Assessment Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
    Examples:
    # Launch interactive wizard
    %(prog)s

  # Scan a single repository
  %(prog)s --repo google/jsonnet

  # Scan repositories from a JSON or YAML file
  %(prog)s --repos-file basejump/inputs/baseJump_final_package_list.yaml

  # Scan with full URL input
  %(prog)s --repo https://github.com/google/jsonnet
        """,
    )
    parser.add_argument(
        "--repo",
        type=str,
        help="GitHub repository URL (e.g., https://github.com/owner/repo or owner/repo)",
    )
    parser.add_argument(
        "--repos-file",
        type=str,
        help="Path to a JSON or YAML file containing repositories to scan",
    )
    return parser


def main() -> int:
    """
    Main entry point for the Security Baseline Assessment Tool.

    Short description:
        Parses arguments, optionally runs the wizard, and executes scan workflows.

    Inputs:
        - Command-line arguments
    Outputs:
        - Assessment results, exit code
    CalledBy: __main__
    """
    parser = create_argument_parser()
    args = parser.parse_args()

    # If no arguments are provided, run the interactive wizard to gather input.
    if len(sys.argv) == 1 and not getattr(args, "repo", None):
        args, should_exit = run_interactive_wizard()
        if should_exit:
            return 0

    # If a repos file is provided, load repositories from the file and run batch scan.
    if getattr(args, "repos_file", None):
        repos_path = Path(args.repos_file)
        # Validate the repos file exists before attempting to load it.
        if not repos_path.exists():
            print(
                f"{Colors.RED}Error: Repos file not found: {args.repos_file}{Colors.ENDC}",
                file=sys.stderr,
            )
            return 1

        repos_to_scan = _load_repos_from_file(args.repos_file)
        # Validate that we found at least one repository entry to scan.
        if not repos_to_scan:
            print(
                f"{Colors.RED}Error: No repository entries found in file: {args.repos_file}{Colors.ENDC}",
                file=sys.stderr,
            )
            return 1
        try:
            return run_batch_scan(repos_to_scan)
        except KeyboardInterrupt:
            print(
                f"\n{Colors.YELLOW}Scan cancelled by user.{Colors.ENDC}",
                file=sys.stderr,
            )
            return 130
    # If a single repository is provided via --repo, run the auto-only scan for that repo.
    if not getattr(args, "repo", None):
        print(
            f"{Colors.RED}Error: provide --repo or run with no args to use the wizard.{Colors.ENDC}",
            file=sys.stderr,
        )
        return 1

    api_timeout = DEFAULT_API_TIMEOUT_SECONDS

    try:
        return run_auto_only_scan(
            args=args,
            requirements_by_level=M1_REQUIREMENTS_BY_LEVEL,
            api_timeout=api_timeout,
        )
    except KeyboardInterrupt:
        print(
            f"\n{Colors.YELLOW}Scan cancelled by user.{Colors.ENDC}",
            file=sys.stderr,
        )
        return 130


if __name__ == "__main__":
    exit(main())
