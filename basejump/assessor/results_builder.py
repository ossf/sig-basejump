"""Result builder for assessor scan reporting."""

from typing import Any

from basejump.assessor.output_formatter import CheckResult
from basejump.assessor.scope import TOTAL_M1_REQUIREMENTS


def build_result_summary(results: list[CheckResult]) -> dict[str, Any]:
    """Build assessment result summary for one scan.

    Evaluates against the 12 automated M1 requirements.

    Inputs:
        - results: Requirement-level check results for one scan
    Outputs:
        - Dict with keys: passed, failed, skipped, errors, evaluated,
          baseline_total, pass_rate_pct, coverage_pct, failures
    CalledBy: runners.run_auto_only_scan
    """
    evaluated = len(results)
    passed = sum(1 for r in results if r.result == "pass")
    failed = sum(1 for r in results if r.result == "fail")
    skipped = sum(1 for r in results if r.result == "skip")
    errors = sum(1 for r in results if r.result == "error")

    pass_rate = round((passed / evaluated) * 100, 2) if evaluated > 0 else 0.0
    coverage = (
        round((evaluated / TOTAL_M1_REQUIREMENTS) * 100, 2)
        if TOTAL_M1_REQUIREMENTS > 0
        else 0.0
    )

    failures = [
        {
            "requirement_id": r.requirement_id,
            "result": r.result,
            "reason": r.reason or r.error_message or "No reason available.",
        }
        for r in results
        if r.result in {"fail", "error"}
    ]

    return {
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "errors": errors,
        "evaluated": evaluated,
        "baseline_total": TOTAL_M1_REQUIREMENTS,
        "pass_rate_pct": pass_rate,
        "coverage_pct": coverage,
        "failures": failures,
    }


def print_result_summary(summary: dict[str, Any], indent: str = "  ") -> None:
    """Print assessment result summary to stdout.

    Inputs:
        - summary: Output from build_result_summary()
        - indent: Prefix indentation for printed lines
    Outputs:
        - None (prints to stdout)
    CalledBy: runners.run_auto_only_scan
    """
    print(
        f"{indent}Maturity Level 1 (auto-check only): "
        f"{summary['passed']}/{summary['evaluated']} passed "
        f"({summary['pass_rate_pct']}%). "
        f"Coverage: {summary['evaluated']}/"
        f"{summary['baseline_total']} ({summary['coverage_pct']}%)."
    )

    failures = summary["failures"]
    if not failures:
        print(f"{indent}Failed checks: none")
        return

    print(f"{indent}Failed checks with reasons:")
    for f in failures:
        print(f"{indent}  - {f['requirement_id']} ({f['result']}): {f['reason']}")
