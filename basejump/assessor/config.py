"""
Shared application configuration
"""

from pathlib import Path

# Base directory for the application, used for constructing paths used by data and outputs
BASEJUMP_DIR = Path(__file__).resolve().parents[1]

# Default timeout for API calls (in seconds)
DEFAULT_API_TIMEOUT_SECONDS = 10

# Default path for JSONL output, relative to the base directory
DEFAULT_JSONL_RELATIVE_PATH = Path("outputs/scans.jsonl")

# Absolute path for JSONL output, constructed from the base directory and relative path
DEFAULT_JSONL_OUTPUT_PATH = BASEJUMP_DIR / DEFAULT_JSONL_RELATIVE_PATH

# Default repositories input file, relative to the base directory
DEFAULT_REPOS_FILE_RELATIVE_PATH = Path("inputs/baseJump_final_package_list.yaml")

# Absolute path for the default repositories input file
DEFAULT_REPOS_FILE_PATH = BASEJUMP_DIR / DEFAULT_REPOS_FILE_RELATIVE_PATH

"""Terminal color constants for CLI output formatting."""


class Colors:
    """ANSI escape-code constants used by CLI output modules."""

    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"
