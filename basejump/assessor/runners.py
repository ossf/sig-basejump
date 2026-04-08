"""Runner orchestration helpers for assessor scans."""

import argparse
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from basejump.assessor.results_builder import (
    build_result_summary,
    print_result_summary,
)
from basejump.assessor.scope import M1_REQUIREMENTS_BY_LEVEL
from basejump.assessor.wizard import print_program_banner
from basejump.basejump_checks import RepositoryAssessmentInput
from basejump.basejump_checks.registry import get_check_instance
from basejump.assessor.config import (
    DEFAULT_API_TIMEOUT_SECONDS,
    DEFAULT_JSONL_OUTPUT_PATH,
    Colors,
)
from basejump.assessor.output_formatter import (
    AssessmentOutput,
    CheckResult,
    append_results_jsonl_row,
    create_repo_data_summary,
)
from basejump.assessor.github_data_fetch import fetch_comprehensive_repo_data


def run_batch_scan(repos_to_scan: list) -> int:
    """Run automated scans on multiple repositories from a repos file.

    Inputs:
        - repos_to_scan: List of repo dictionaries loaded from repos file
    Outputs:
        - Exit code integer (0 for success, 1 for configuration/data failures)
    """
    script_dir = Path(__file__).parent.parent

    api_timeout = DEFAULT_API_TIMEOUT_SECONDS
    jsonl_output_path = DEFAULT_JSONL_OUTPUT_PATH

    print_program_banner(script_dir, "🔒 BATCH SECURITY BASELINE SCAN")
    print(f"{Colors.CYAN}Repos to scan: {len(repos_to_scan)}{Colors.ENDC}\n")
    print(f"{Colors.DIM}Scope: Maturity Level 1 Automated Checks Only{Colors.ENDC}\n")
    print(f"{Colors.DIM}Output artifact: {jsonl_output_path}{Colors.ENDC}\n")

    successful_scans = 0
    failed_scans = 0
    for index, repo_entry in enumerate(repos_to_scan, 1):
        url = repo_entry.get("url", "")
        repo_id = (
            "/".join(url.rstrip("/").split("/")[-2:]) if "github.com" in url else url
        )

        print(f"\n{Colors.BOLD}[{index}/{len(repos_to_scan)}] {repo_id}{Colors.ENDC}")

        batch_repo_args = argparse.Namespace(repo=repo_id)
        exit_code = run_auto_only_scan(
            args=batch_repo_args,
            requirements_by_level=M1_REQUIREMENTS_BY_LEVEL,
            api_timeout=api_timeout,
        )
        if exit_code == 0:
            successful_scans += 1
            continue
        failed_scans += 1

    print(
        f"{Colors.BOLD}Summary:{Colors.ENDC} completed {successful_scans}/{len(repos_to_scan)} scans "
        f"(failed={failed_scans}). Results appended to {jsonl_output_path}\n"
    )

    return 1 if failed_scans > 0 else 0


def run_auto_only_scan(
    args,
    requirements_by_level: dict[str, list[dict]],
    api_timeout: int,
) -> int:
    """Run automated checks for a single repository.

    Inputs:
        - args: Parsed command-line arguments (must include repo)
        - requirements_by_level: Requirements grouped by maturity level
        - api_timeout: GitHub API timeout in seconds
    Outputs:
        - Exit code integer (0 success, 1 on fetch failure)
    CalledBy: run_batch_scan, basejump_assessor.main
    """
    print(f"{Colors.CYAN}Running in automated check mode...{Colors.ENDC}")
    print(f"{Colors.CYAN}Repository: {args.repo}{Colors.ENDC}")
    print(f"{Colors.CYAN}Fetching comprehensive repository data...{Colors.ENDC}")

    repo_data = fetch_comprehensive_repo_data(args.repo, timeout=api_timeout)

    if not repo_data:
        print(
            f"{Colors.RED}Error: Could not fetch repository data for {args.repo}{Colors.ENDC}",
            file=sys.stderr,
        )
        return 1

    print(f"{Colors.GREEN}✓ Successfully fetched repository data{Colors.ENDC}\n")

    scan_id = str(uuid.uuid4())
    start_time = datetime.now(timezone.utc).isoformat()

    context = RepositoryAssessmentInput(repo_data=repo_data)

    results: list[CheckResult] = []
    for level in ["Maturity Level 1"]:
        level_requirements = requirements_by_level.get(level, [])
        if not level_requirements:
            continue

        print(f"{Colors.BOLD}{Colors.CYAN}━━━ {level.upper()} ━━━{Colors.ENDC}")

        for requirement in level_requirements:
            checker = get_check_instance(requirement["requirement_id"])
            if checker is None:
                continue

            check_start = time.time()
            try:
                result = checker.check(context)
                check_time_ms = (time.time() - check_start) * 1000

                if result is True:
                    result_str = "pass"
                    print(
                        f"  {Colors.GREEN}✓{Colors.ENDC} {requirement['requirement_id']}"
                    )
                elif result is False:
                    result_str = "fail"
                    print(
                        f"  {Colors.RED}✗{Colors.ENDC} {requirement['requirement_id']}"
                    )
                else:
                    result_str = "skip"
                    print(
                        f"  {Colors.YELLOW}?{Colors.ENDC} {requirement['requirement_id']}"
                    )

                reason = checker.build_reason(context, result)
                results.append(
                    CheckResult(
                        requirement_id=requirement["requirement_id"],
                        result=result_str,
                        maturity_level=level,
                        category=requirement["category"],
                        control_id=requirement["control_id"],
                        requirement_text=requirement["requirement_text"],
                        data_sources=checker.data_sources_required,
                        reason=reason,
                        execution_time_ms=check_time_ms,
                    )
                )
            except Exception as error:
                check_time_ms = (time.time() - check_start) * 1000
                print(
                    f"  {Colors.RED}!{Colors.ENDC} {requirement['requirement_id']} (error)"
                )
                results.append(
                    CheckResult(
                        requirement_id=requirement["requirement_id"],
                        result="error",
                        maturity_level=level,
                        category=requirement["category"],
                        control_id=requirement["control_id"],
                        requirement_text=requirement["requirement_text"],
                        data_sources=checker.data_sources_required,
                        reason=f"Check raised an exception: {str(error)}",
                        error_message=str(error),
                        execution_time_ms=check_time_ms,
                    )
                )

        print()

    end_time = datetime.now(timezone.utc).isoformat()
    repo_data_summary = create_repo_data_summary(repo_data)

    assessment_output = AssessmentOutput(
        repository=args.repo,
        scan_id=scan_id,
        started_at=start_time,
        completed_at=end_time,
        results=results,
        repo_data_summary=repo_data_summary,
    )

    jsonl_output_path = DEFAULT_JSONL_OUTPUT_PATH
    append_results_jsonl_row(
        output=assessment_output,
        jsonl_output_path=jsonl_output_path,
    )
    print(f"{Colors.GREEN}✓ Results appended to {jsonl_output_path}{Colors.ENDC}")

    summary = build_result_summary(results)

    print(f"{Colors.BOLD}{'='*50}{Colors.ENDC}")
    print(f"{Colors.BOLD}SUMMARY{Colors.ENDC}")
    print(f"  Passed:  {Colors.GREEN}{summary['passed']}{Colors.ENDC}")
    print(f"  Failed:  {Colors.RED}{summary['failed']}{Colors.ENDC}")
    print(f"  Skipped: {Colors.YELLOW}{summary['skipped']}{Colors.ENDC}")
    print(f"  Total:   {summary['evaluated']}")
    print(
        f"  Auto-check Pass Rate: {summary['pass_rate_pct']}% "
        f"{Colors.DIM}(non-automated controls excluded){Colors.ENDC}"
    )
    print_result_summary(summary, indent="  ")
    print(f"{Colors.BOLD}{'='*50}{Colors.ENDC}")

    return 0
