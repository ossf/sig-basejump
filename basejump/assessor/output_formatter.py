"""Output formatter for assessment results.

Produces a single comprehensive JSON output containing all assessment data:
summary stats, detailed per-check results, timing, data sources, and
repo metadata when available.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class CheckResult:
    """Single check result data."""

    requirement_id: str
    result: str  # "pass", "fail", "skip", "error"
    maturity_level: str
    category: str
    control_id: str
    requirement_text: str = ""
    data_sources: tuple = ()
    reason: str | None = None
    error_message: str | None = None
    execution_time_ms: float | None = None


@dataclass
class AssessmentOutput:
    """Complete assessment output data."""

    repository: str
    scan_id: str
    started_at: str
    completed_at: str
    results: list[CheckResult]
    repo_data_summary: dict | None = None


def format_results(output: AssessmentOutput) -> str:
    """Format assessment results as pretty-printed JSON."""
    data = format_results_payload(output)
    return json.dumps(data, indent=2, default=str)


def format_results_jsonl_line(output: AssessmentOutput) -> str:
    """Serialize one assessment output as a single JSONL-safe line."""
    data = format_results_payload(output)
    return json.dumps(data, separators=(",", ":"), default=str)


def append_results_jsonl_row(
    output: AssessmentOutput,
    jsonl_output_path: Path,
) -> None:
    """Append one assessment output row to a JSONL file."""
    jsonl_line = format_results_jsonl_line(output)
    jsonl_output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(jsonl_output_path, "a", encoding="utf-8") as file_handle:
        file_handle.write(jsonl_line)
        file_handle.write("\n")


def format_results_payload(output: AssessmentOutput) -> dict[str, Any]:
    """Build the single comprehensive assessment output dictionary.

    Inputs:
        - output: AssessmentOutput dataclass with all results
    Outputs:
        - Dictionary payload with summary, detailed results, and repo metadata
    CalledBy: format_results, format_results_jsonl_line
    """
    total = len(output.results)
    passed = sum(1 for r in output.results if r.result == "pass")
    failed = sum(1 for r in output.results if r.result == "fail")
    skipped = sum(1 for r in output.results if r.result == "skip")
    errors = sum(1 for r in output.results if r.result == "error")
    pass_rate = round((passed / total) * 100, 2) if total > 0 else 0.0

    detailed_results = []
    for r in output.results:
        result_dict: dict[str, Any] = {
            "requirement_id": r.requirement_id,
            "result": r.result,
            "maturity_level": r.maturity_level,
            "category": r.category,
            "control_id": r.control_id,
            "requirement_text": r.requirement_text,
            "data_sources": list(r.data_sources),
        }
        if r.reason:
            result_dict["reason"] = r.reason
        if r.error_message:
            result_dict["error_message"] = r.error_message
        if r.execution_time_ms is not None:
            result_dict["execution_time_ms"] = r.execution_time_ms
        detailed_results.append(result_dict)

    data: dict[str, Any] = {
        "repository": output.repository,
        "scan_id": output.scan_id,
        "started_at": output.started_at,
        "completed_at": output.completed_at,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "errors": errors,
            "pass_rate": pass_rate,
        },
        "detailed_results": detailed_results,
    }

    if output.repo_data_summary:
        data["repo_data_summary"] = output.repo_data_summary

    return data


def create_repo_data_summary(repo_data: dict | None) -> dict | None:
    """Extract key metadata from repo_data for assessment output."""
    if not repo_data:
        return None

    summary: dict[str, Any] = {
        "owner": repo_data.get("owner"),
        "repo": repo_data.get("repo"),
        "url": repo_data.get("url"),
        "data_available": {
            "community_profile": repo_data.get("community_profile") is not None,
            "repo_metadata": repo_data.get("repo_metadata") is not None,
            "languages": repo_data.get("languages") is not None,
            "root_contents": repo_data.get("root_contents") is not None,
            "releases": repo_data.get("releases") is not None,
            "repo_tree": repo_data.get("repo_tree") is not None,
            "branch_protection": repo_data.get("branch_protection") is not None,
            "org_data": repo_data.get("org_data") is not None,
            "workflows": len(repo_data.get("workflows", [])) > 0,
        },
    }

    if repo_data.get("root_contents"):
        summary["root_contents_count"] = len(repo_data["root_contents"])
    if repo_data.get("releases"):
        summary["releases_count"] = len(repo_data["releases"])
    if repo_data.get("repo_tree"):
        summary["tree_file_count"] = len(repo_data["repo_tree"].get("tree", []))
    if repo_data.get("workflows"):
        summary["workflow_count"] = len(repo_data["workflows"])

    if repo_data.get("files"):
        summary["detected_files"] = {
            k: v is not None for k, v in repo_data["files"].items()
        }

    return summary
