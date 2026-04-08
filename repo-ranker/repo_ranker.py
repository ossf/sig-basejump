#!/usr/bin/env python3
"""
Simple GitHub repository scoring script.
Assesses repos based on specific criteria with point values.
"""

import sys
from pathlib import Path

# Add workspace root to Python path for shared project imports.
workspace_root = Path(__file__).resolve().parent.parent
workspace_root_str = str(workspace_root)
if workspace_root_str not in sys.path:
    sys.path.insert(0, workspace_root_str)

from typing import Dict, List, Any
import argparse
import requests
import json
import os
from urllib.parse import urlparse
from datetime import datetime, timedelta

from basejump.assessor.github_data_fetch import get_github_auth


class RepoRanker:
    # Class-level cache for Debian security tracker data
    _debian_security_data = None
    _debian_data_loaded = False

    @classmethod
    def _load_debian_security_data(cls):
        """
        Load Debian security tracker data once and cache it at class level.

        Inputs: None
        Outputs: Dictionary of Debian security tracker data or None if not found
        CalledBy: check_cves()
        """
        if cls._debian_data_loaded:
            return cls._debian_security_data

        debian_file = os.path.join(
            os.path.dirname(__file__), "data", "debian-security-tracker.json"
        )

        if not os.path.exists(debian_file):
            cls._debian_data_loaded = True
            cls._debian_security_data = None
            return None

        print("Loading Debian security tracker data (one-time load)...")
        with open(debian_file, "r") as f:
            cls._debian_security_data = json.load(f)
        cls._debian_data_loaded = True

        return cls._debian_security_data

    def __init__(self, github_url: str, debug: bool = False):
        """
        Initialize RepoRanker.

        Inputs:
            - github_url: GitHub repository URL to assess
            - debug: Enable debug output showing data sources and snippets
        Outputs: None
        CalledBy: main(), process_yaml_file()
        """
        self.github_url = github_url
        self.score = 0
        self.details = []
        self.structured_data = {}  # Store structured assessment data
        self.debug = debug
        self.owner, self.repo = self._parse_github_url(github_url)
        self.github_auth = get_github_auth()

    def _parse_github_url(self, url: str) -> tuple:
        """
        Parse GitHub URL to extract owner and repo name.

        Inputs: url - GitHub repository URL
        Outputs: tuple of (owner, repo_name)
        CalledBy: __init__()
        """
        parsed = urlparse(url)
        path_parts = parsed.path.strip("/").split("/")
        if len(path_parts) >= 2:
            return path_parts[0], path_parts[1]
        raise ValueError(f"Invalid GitHub URL: {url}")

    def _debug_log(self, source: str, data: Any, snippet_key: str | None = None):
        """
        Log debug information showing data source and snippet.

        Inputs:
            - source: Description of the data source (e.g., API endpoint, file path)
            - data: The full data object or response
            - snippet_key: Optional key to extract specific snippet from data dict
        Outputs: None (prints to console)
        CalledBy: All check methods when debug mode is enabled
        """
        if not self.debug:
            return

        print(f"\n🔍 DEBUG: {source}")
        print("─" * 60)

        if isinstance(data, dict):
            if snippet_key and snippet_key in data:
                snippet = data[snippet_key]
                print(
                    f"Relevant field '{snippet_key}': {json.dumps(snippet, indent=2)[:500]}"
                )
            else:
                # Show first few keys or entire dict if small
                print(f"Data preview: {json.dumps(data, indent=2)[:800]}")
        elif isinstance(data, str):
            print(f"Data: {data[:500]}")
        else:
            print(f"Data: {str(data)[:500]}")
        print("─" * 60)

    def _is_bot(self, username: str) -> bool:
        """
        Detect if a username is a bot.

        Inputs: username - GitHub username to check
        Outputs: True if username appears to be a bot, False otherwise
        CalledBy: check_contributor_count()
        """
        if not username:
            return False

        username_lower = username.lower()

        # Check for [bot] suffix (e.g., "dependabot[bot]", "github-actions[bot]")
        if "[bot]" in username_lower:
            return True

        # Check for usernames ending in "bot" (e.g., "netdatabot", "renovatebot")
        if username_lower.endswith("bot"):
            return True

        # Check for known bot patterns
        bot_patterns = [
            "bot-",
            "-bot-",
            "automation",
            "ci-",
            "-ci",
        ]

        for pattern in bot_patterns:
            if pattern in username_lower:
                return True

        return False

    def check_website_url(self) -> int:
        """
        Check if project has a website URL.

        Inputs: None (uses instance attributes)
        Outputs: Points awarded (0-1)
        CalledBy: calculate_score()
        """
        try:
            api_url = f"https://api.github.com/repos/{self.owner}/{self.repo}"
            response = self.github_auth.get(api_url)
            response.raise_for_status()
            data = response.json()

            self._debug_log(f"Source: GitHub API - {api_url}", data, "homepage")

            homepage = data.get("homepage")
            has_website = bool(homepage and homepage.strip())

            # Store structured data
            self.structured_data["website"] = {
                "has_website": has_website,
                "url": homepage if has_website else None,
                "points": 0 if has_website else 1,
            }

            if not has_website:
                points = 1
                self.details.append(f"No website URL: +{points} points")
                return points
            else:
                self.details.append(f"Website URL found ({homepage}): +0 points")
                return 0
        except Exception as e:
            print(f"Error fetching website URL: {e}")
            points = 1
            self.structured_data["website"] = {
                "has_website": None,
                "url": None,
                "points": points,
                "error": str(e),
            }
            self.details.append(f"Error checking website URL: +{points} points")
            return points

    def check_cves(self) -> int:
        """
        Check for CVEs in the project using Debian Security Tracker.
        Uses total CVE count to gauge attack surface exposure.

        Scoring based on Census methodology:
        - 0 CVEs: +10 points (no known exposure)
        - 1 CVE: +1 point
        - 2-3 CVEs: +2 points
        - 4+ CVEs: +3 points

        Inputs: None (uses instance attributes)
        Outputs: Points awarded based on CVE count
        CalledBy: calculate_score()
        """
        try:
            # Load Debian security tracker data (cached at class level)
            debian_data = self._load_debian_security_data()

            if debian_data is None:
                self.structured_data["cves"] = {
                    "found": False,
                    "count": 0,
                    "points": 0,
                    "error": "Debian tracker file not found",
                }
                self.details.append("Debian tracker file not found: +0 points")
                return 0

            # Look up the package by repo name (lowercase)
            package_name = self.repo.lower()

            if package_name not in debian_data:
                points = 10
                self.structured_data["cves"] = {
                    "found": False,
                    "package_name": package_name,
                    "count": 0,
                    "points": points,
                }
                self.details.append(
                    f"No CVEs found for package '{package_name}': +{points} points"
                )
                return points

            package_cves = debian_data[package_name]

            # Count only actual CVEs (entries starting with "CVE-")
            cve_count = sum(
                1 for cve_id in package_cves.keys() if cve_id.startswith("CVE-")
            )

            self._debug_log(
                "Source: Debian Security Tracker (cached) - debian-security-tracker.json",
                {
                    "package": package_name,
                    "cve_count": cve_count,
                    "sample_cves": list(package_cves.keys())[:5],
                },
            )

            # Scoring based on CVE count (exposure to attack)
            if cve_count == 0:
                points = 10
                category = "none"
                self.details.append(f"No CVEs ({cve_count}): +{points} points")
            elif cve_count == 1:
                points = 1
                category = "low"
                self.details.append(f"1 CVE: +{points} point")
            elif 2 <= cve_count <= 3:
                points = 2
                category = "medium"
                self.details.append(f"{cve_count} CVEs: +{points} points")
            else:  # 4+
                points = 3
                category = "high"
                self.details.append(f"{cve_count} CVEs (4+): +{points} points")

            # Store structured data
            self.structured_data["cves"] = {
                "found": cve_count > 0,
                "package_name": package_name,
                "count": cve_count,
                "category": category,
                "points": points,
            }

            return points

        except Exception as e:
            print(f"Error fetching CVE data: {e}")
            self.details.append("Error checking CVEs: +0 points")
            return 0

    def check_contributor_count(self) -> int:
        """
        Check 12-month contributor count.

        Inputs: None (uses instance attributes)
        Outputs: Points awarded (0 contributors = 5, 1-3 = 4, unknown/blank = 1)
        CalledBy: calculate_score()
        """
        try:
            # Calculate date 12 months ago
            since_date = datetime.now() - timedelta(days=365)
            since_str = since_date.isoformat()

            # Fetch commits from last 12 months
            api_url = f"https://api.github.com/repos/{self.owner}/{self.repo}/commits"
            params = {"since": since_str, "per_page": 100}

            all_contributors = set()
            contributor_last_commit = (
                {}
            )  # Track most recent commit date per contributor
            page = 1

            while True:
                params["page"] = page
                response = self.github_auth.get(api_url, params=params)
                response.raise_for_status()
                commits = response.json()

                if not commits:
                    break

                for commit in commits:
                    if commit.get("author") and commit["author"].get("login"):
                        author_login = commit["author"]["login"]
                        all_contributors.add(author_login)

                        # Track most recent commit date for this contributor
                        commit_date = (
                            commit.get("commit", {}).get("author", {}).get("date")
                        )
                        if commit_date:
                            if author_login not in contributor_last_commit:
                                contributor_last_commit[author_login] = commit_date
                            else:
                                # Keep the most recent date
                                if commit_date > contributor_last_commit[author_login]:
                                    contributor_last_commit[author_login] = commit_date

                # Stop if we've fetched less than per_page (last page)
                if len(commits) < 100:
                    break

                page += 1
                # Limit to avoid rate limiting for now
                if page > 10:
                    break

            # Separate bots from human contributors
            bots = {c for c in all_contributors if self._is_bot(c)}
            human_contributors = all_contributors - bots
            bot_count = len(bots)
            contributor_count = len(human_contributors)

            # Get top 10 most recent contributors, then filter out bots, then take top 3
            top_recent_human = []
            if contributor_last_commit:
                # Get top 10 most recent (including bots)
                top_10_recent = sorted(
                    contributor_last_commit.items(), key=lambda x: x[1], reverse=True
                )[:10]

                # Filter out bots and take top 3 humans
                top_recent_human = [
                    (login, date)
                    for login, date in top_10_recent
                    if not self._is_bot(login)
                ][:3]

                self._debug_log(
                    f"Source: GitHub API - {api_url}?since={since_str}",
                    {
                        "total_contributors_human": contributor_count,
                        "total_bots": bot_count,
                        "bot_list": list(bots) if bots else [],
                        "top_3_most_recent_humans": [
                            {"contributor": login, "last_commit_date": date}
                            for login, date in top_recent_human
                        ],
                    },
                )

            if contributor_count == 0:
                points = 5
                msg = f"Zero contributors (12 months)"
                if bot_count > 0:
                    msg += f" ({bot_count} bot{'s' if bot_count > 1 else ''})"
                self.details.append(f"{msg}: +{points} points")
            elif 1 <= contributor_count <= 3:
                points = 4
                msg = f"{contributor_count} contributor{'s' if contributor_count > 1 else ''} (12 months)"
                if bot_count > 0:
                    msg += f" + {bot_count} bot{'s' if bot_count > 1 else ''}"
                self.details.append(f"{msg}: +{points} points")
            else:
                points = 0
                msg = f"{contributor_count} contributors (12 months)"
                if bot_count > 0:
                    msg += f" + {bot_count} bot{'s' if bot_count > 1 else ''}"
                self.details.append(f"{msg}: +{points} points")

            # Store structured data
            self.structured_data["contributors"] = {
                "count": contributor_count,
                "bot_count": bot_count,
                "top_3_recent": [
                    {"username": login, "last_commit": date}
                    for login, date in top_recent_human
                ],
                "points": points,
            }

            return points

        except Exception as e:
            print(f"Error fetching contributor count: {e}")
            points = 1
            self.structured_data["contributors"] = {
                "count": None,
                "error": str(e),
                "points": points,
            }
            self.details.append(f"Unknown contributor count (error): +{points} points")
            return points

    def check_main_language(self) -> int:
        """
        Check if C or C++ is the main/majority language.

        Inputs: None (uses instance attributes)
        Outputs: Points awarded (2 if C/C++ is the main language)
        CalledBy: calculate_score()
        """
        try:
            api_url = f"https://api.github.com/repos/{self.owner}/{self.repo}/languages"
            response = self.github_auth.get(api_url)
            response.raise_for_status()
            languages = response.json()

            if not languages:
                self.structured_data["language"] = {
                    "main_language": None,
                    "percentage": 0,
                    "is_c_cpp": False,
                    "points": 0,
                }
                self.details.append("No language data available: +0 points")
                return 0

            # Calculate total bytes and percentages
            total_bytes = sum(languages.values())
            language_percentages = {
                lang: (bytes_count / total_bytes) * 100
                for lang, bytes_count in languages.items()
            }

            self._debug_log(
                f"Source: GitHub API - {api_url}",
                {
                    "languages_bytes": languages,
                    "language_percentages": {
                        k: f"{v:.1f}%" for k, v in language_percentages.items()
                    },
                },
            )

            # Find the language with highest percentage
            main_language = max(
                language_percentages, key=lambda x: language_percentages[x]
            )
            main_percentage = language_percentages[main_language]
            is_c_cpp = main_language in ["C", "C++"]

            # Store structured data
            self.structured_data["language"] = {
                "main_language": main_language,
                "percentage": round(main_percentage, 1),
                "is_c_cpp": is_c_cpp,
                "all_languages": {
                    k: round(v, 1) for k, v in language_percentages.items()
                },
                "points": 2 if is_c_cpp else 0,
            }

            # Check if C or C++ is the main language
            if is_c_cpp:
                points = 2
                self.details.append(
                    f"Main language is {main_language} ({main_percentage:.1f}%): +{points} points"
                )
                return points
            else:
                self.details.append(
                    f"Main language is {main_language} ({main_percentage:.1f}%): +0 points"
                )
                return 0

        except Exception as e:
            print(f"Error fetching language data: {e}")
            self.structured_data["language"] = {
                "main_language": None,
                "error": str(e),
                "points": 0,
            }
            self.details.append("Error checking main language: +0 points")
            return 0

    def calculate_score(self) -> Dict:
        """
        Run all checks and calculate total score.

        Inputs: None (uses instance attributes)
        Outputs: Dictionary containing URL, total score, detailed breakdown, and legacy details
        CalledBy: process_yaml_file(), main()
        """
        self.score = 0
        self.details = []
        self.structured_data = {}  # Reset structured data

        print(f"\nAssessing repository: {self.github_url}\n")
        print("=" * 60)

        # Run all checks
        self.score += self.check_website_url()
        self.score += self.check_cves()
        self.score += self.check_contributor_count()
        self.score += self.check_main_language()

        return {
            "url": self.github_url,
            "total_score": self.score,
            **self.structured_data,  # Unpack all structured data at top level
            "details": self.details,  # Keep legacy text details for backward compatibility
        }

    def print_results(self):
        """
        Print assessment results.

        Inputs: None (uses instance attributes)
        Outputs: None (prints to console)
        CalledBy: main()
        """
        print("\nAssessment Details:")
        print("-" * 60)
        for detail in self.details:
            print(f"  • {detail}")
        print("-" * 60)
        print(f"\nTotal Score: {self.score} points\n")


def process_yaml_file(
    yaml_file: str,
    output_file: str | None = None,
    debug: bool = False,
    filter_repos: list | None = None,
):
    """
    Process multiple repositories from a YAML file.

    Short description:
        Loads package repos from YAML, scores each repo, and writes sorted JSON results.

    Inputs:
        - yaml_file: Path to YAML file containing package list
        - output_file: Optional path for JSON output
        - debug: Enable debug mode for detailed data source logging
        - filter_repos: List of repo names to process (if None or empty, process all)
    Outputs:
        - List of assessment result dictionaries sorted by total score descending
    CalledBy: main()
    """
    import yaml

    with open(yaml_file, "r") as f:
        data = yaml.safe_load(f)

    packages = data.get("packages", [])

    # Filter packages if filter_repos is specified
    if filter_repos:
        packages = [pkg for pkg in packages if pkg["repo_name"] in filter_repos]
        if not packages:
            print(f"\nNo matching repos found for: {', '.join(filter_repos)}")
            return []

    all_results = []

    print(f"\n{'=' * 80}")
    print(f"Processing {len(packages)} repositories from {yaml_file}")
    if filter_repos:
        print(f"Filtered to: {', '.join(filter_repos)}")
    if debug:
        print("DEBUG MODE ENABLED - Showing data sources and snippets")
    print(f"{'=' * 80}\n")

    for i, pkg in enumerate(packages, 1):
        url = pkg["url"]
        repo_name = pkg["repo_name"]

        print(f"\n[{i}/{len(packages)}] Processing: {repo_name}")
        print("-" * 80)

        ranker = RepoRanker(url, debug=debug)
        results = ranker.calculate_score()

        # Add package metadata to results
        results["repo_name"] = repo_name
        results["github_stars"] = pkg.get("github_stars")
        results["debian_stars"] = pkg.get("debian_stars")

        all_results.append(results)
        ranker.print_results()

    # Sort results by total_score descending for output
    all_results_sorted = sorted(
        all_results, key=lambda x: x["total_score"], reverse=True
    )

    # Print summary
    print(f"\n{'=' * 80}")
    print("SUMMARY")
    print(f"{'=' * 80}\n")
    print(f"{'Repo':<25} {'Stars':<10} {'Score':<10}")
    print("-" * 80)

    for result in all_results_sorted:
        print(
            f"{result['repo_name']:<25} {result['github_stars']:<10} {result['total_score']:<10}"
        )

    # Save to output file if specified (sorted by score)
    if output_file:
        with open(output_file, "w") as f:
            json.dump(all_results_sorted, f, indent=2)
        print(f"\n✓ Results saved to {output_file}")

    return all_results_sorted


def add_timestamp_to_output_filename(
    output_file: str, timestamp: str | None = None
) -> str:
    """
    Build a timestamped JSON output filename for repo-ranker results.

    Short description:
        Appends an MMDDYY_HHMMSS timestamp to the provided output filename.

    Inputs:
        - output_file: Base output path from CLI args or defaults
        - timestamp: Optional precomputed timestamp string
    Outputs:
        - Output path with timestamp inserted before file extension
    CalledBy: main()
    """
    directory, filename = os.path.split(output_file)
    stem, extension = os.path.splitext(filename)

    if not stem:
        stem = "scoring_results"
    if not extension:
        extension = ".json"

    ts = timestamp or datetime.now().strftime("%m%d%y_%H%M%S")
    timestamped_name = f"{stem}_{ts}{extension}"
    return os.path.join(directory, timestamped_name)


def main():
    """
    Main entry point for repo_ranker.

    Short description:
        Parses CLI arguments and runs single-repo or YAML batch scoring workflows.

    Inputs:
        - Command line arguments from argparse
    Outputs:
        - None (prints assessment output and optionally writes JSON to disk)
    CalledBy: Script execution
    """
    parser = argparse.ArgumentParser(
        description="Assess GitHub repository and calculate risk score"
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="GitHub repository URL or path to YAML file with package list",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Base output JSON path for results (timestamp is always appended)",
        default=None,
    )
    parser.add_argument(
        "-d",
        "--debug",
        help="Enable debug mode to show data sources and snippets",
        action="store_true",
    )
    parser.add_argument(
        "-r",
        "--repos",
        help="Specific repo names to process (comma-separated, only with YAML input)",
        default=None,
    )

    args = parser.parse_args()

    # Interactive mode if no input provided
    if not args.input:
        args.input = interactive_mode()
        if not args.input:
            print("No input provided. Exiting.")
            return

    # Parse filter repos if provided
    filter_repos = None
    if args.repos:
        filter_repos = [r.strip() for r in args.repos.split(",")]

    # Check if input is a YAML file
    if args.input.endswith(".yaml") or args.input.endswith(".yml"):
        # Set base output path and always apply timestamp to support multiple runs
        output_base = args.output
        if not output_base:
            output_base = os.path.join(
                os.path.dirname(__file__), "outputs", "scoring_results.json"
            )
        os.makedirs(os.path.dirname(output_base), exist_ok=True)

        timestamp = datetime.now().strftime("%m%d%y_%H%M%S")
        output_file = add_timestamp_to_output_filename(output_base, timestamp)

        process_yaml_file(
            args.input, output_file, debug=args.debug, filter_repos=filter_repos
        )
    else:
        # Single URL mode
        ranker = RepoRanker(args.input, debug=args.debug)
        results = ranker.calculate_score()
        ranker.print_results()


def interactive_mode():
    """
    Interactive mode for selecting a repository or entering a URL.

    Inputs: None (prompts user for input)
    Outputs: GitHub URL string or None if user cancels
    CalledBy: main()
    """
    import yaml

    print("\n" + "=" * 80)
    print("REPO RANKER - Interactive Mode")
    print("=" * 80 + "\n")

    # Default YAML file path
    default_yaml = os.path.join(
        os.path.dirname(__file__), "data", "baseJump_beta_package_list.yaml"
    )

    print("Options:")
    print("  1. Enter a GitHub repository URL")
    print("  2. Select from package list")
    print("  3. Process all packages from YAML")
    print()

    choice = input("Choose an option (1-3, or 'q' to quit): ").strip()

    if choice.lower() == "q":
        return None

    if choice == "1":
        url = input("\nEnter GitHub repository URL: ").strip()
        if url:
            return url
        return None

    elif choice == "2":
        # Load and display package list
        if not os.path.exists(default_yaml):
            print(f"\nError: Package list not found at {default_yaml}")
            return None

        with open(default_yaml, "r") as f:
            data = yaml.safe_load(f)

        packages = data.get("packages", [])

        if not packages:
            print("\nNo packages found in YAML file.")
            return None

        print(f"\n{'=' * 80}")
        print(f"Available Packages ({len(packages)} total)")
        print("=" * 80 + "\n")

        for i, pkg in enumerate(packages, 1):
            repo_name = pkg["repo_name"]
            stars = pkg.get("github_stars", "N/A")
            print(f"  {i:2d}. {repo_name:<25} (⭐ {stars})")

        print()
        selection = input(
            f"Select package number (1-{len(packages)}, or 'q' to quit): "
        ).strip()

        if selection.lower() == "q":
            return None

        try:
            idx = int(selection) - 1
            if 0 <= idx < len(packages):
                return packages[idx]["url"]
            else:
                print(f"\nInvalid selection. Please choose 1-{len(packages)}")
                return None
        except ValueError:
            print("\nInvalid input. Please enter a number.")
            return None

    elif choice == "3":
        return default_yaml

    else:
        print("\nInvalid option. Please choose 1-3.")
        return None


if __name__ == "__main__":
    main()
