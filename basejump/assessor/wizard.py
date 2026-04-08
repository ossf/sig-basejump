"""Interactive wizard and banner helpers for assessor CLI."""

import argparse
from pathlib import Path

from basejump.assessor.config import Colors, DEFAULT_REPOS_FILE_PATH


DEFAULT_SINGLE_REPO = "google/jsonnet"


def load_ascii_banner(script_dir: Path) -> str:
    """Read the bj_ascii_art.txt banner file used for CLI startup output."""
    banner_file = script_dir / "assessor" / "bj_ascii_art.txt"
    with open(banner_file, "r", encoding="utf-8") as file_handle:
        content = file_handle.read().rstrip("\n")
    return content


def print_program_banner(script_dir: Path, subtitle: str) -> None:
    """Display the configured ASCII banner with a subtitle fallback."""
    banner_text = load_ascii_banner(script_dir)
    if banner_text:
        print(f"\n{Colors.BOLD}{Colors.HEADER}{banner_text}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.CYAN}{subtitle}{Colors.ENDC}\n")
        return

    print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*70}")
    print(f"  {subtitle}")
    print(f"{'='*70}{Colors.ENDC}\n")


def is_valid_repo_input(repo_input: str) -> bool:
    """Check whether input matches owner/repo or full GitHub URL format."""
    value = repo_input.strip()
    if not value:
        return False

    if value.startswith("https://github.com/"):
        parts = value.rstrip("/").split("/")
        return len(parts) >= 5 and bool(parts[-2]) and bool(parts[-1])

    parts = value.split("/")
    return len(parts) == 2 and all(parts)


def run_interactive_wizard() -> tuple[argparse.Namespace, bool]:
    """Prompt for scan mode and options in an interactive wizard.

    Inputs:
        - None (reads from stdin)
    Outputs:
        - Tuple of (args namespace, should_exit flag)
    """
    script_dir = Path(__file__).parent.parent
    print_program_banner(script_dir, "🔒 OSSF SECURITY BASELINE ASSESSMENT TOOL")

    print(f"{Colors.BOLD}Select scan mode:{Colors.ENDC}\n")
    print("  1. Scan a single repository")
    print("  2. Scan repositories from file (JSON or YAML)")
    print("  3. Exit")
    print()

    while True:
        choice = input(f"{Colors.CYAN}Enter choice [1-3]: {Colors.ENDC}").strip()
        if choice in ("1", "2", "3"):
            break
        print(f"{Colors.RED}Invalid choice. Please enter 1-3.{Colors.ENDC}")

    args = argparse.Namespace(
        repo=None,
        repos_file=None,
        wizard_used=True,
    )
    # If the user chooses to exit, return the args and a flag indicating to exit.
    if choice == "3":
        return args, True

    # For single repo choice, prompt for the repository input and validate it.
    if choice == "1":
        print()
        print(
            f"{Colors.DIM}Examples: google/jsonnet or https://github.com/google/jsonnet{Colors.ENDC}"
        )
        while True:
            repo_input = input(
                f"{Colors.CYAN}Enter repository (owner/repo or GitHub URL) [{DEFAULT_SINGLE_REPO}]: {Colors.ENDC}"
            ).strip()
            args.repo = repo_input or DEFAULT_SINGLE_REPO
            if is_valid_repo_input(args.repo):
                break
            print(
                f"{Colors.RED}Invalid repository format. Use owner/repo or full GitHub URL.{Colors.ENDC}"
            )
        return args, False

    # For repos file choice, prompt for the file path and validate existence.
    print()
    args.repos_file = str(DEFAULT_REPOS_FILE_PATH)

    if not args.repos_file or not Path(args.repos_file).exists():
        print(
            f"{Colors.RED}Configured repos file not found: {args.repos_file}{Colors.ENDC}"
        )
        return args, True

    return args, False
