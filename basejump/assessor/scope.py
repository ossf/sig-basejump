"""Maturity Level 1 requirement scope constants.

Canonical metadata for the 12 M1 requirements with automated checks.
Matches CHECK_CLASS_MAP in basejump_checks/registry.py.
"""

M1_REQUIREMENTS: list[dict] = [
    {
        "requirement_id": "OSPS-BR-03.01",
        "category": "Build & Release",
        "control_id": "OSPS-BR-03",
        "requirement_text": (
            "When the project lists a URI as an official project channel, "
            "that URI MUST be exclusively delivered using encrypted channels."
        ),
    },
    {
        "requirement_id": "OSPS-BR-03.02",
        "category": "Build & Release",
        "control_id": "OSPS-BR-03",
        "requirement_text": (
            "When the project lists a URI as an official distribution channel, "
            "that channel MUST be protected from adversary-in-the-middle attacks "
            "using cryptographically authenticated channels."
        ),
    },
    {
        "requirement_id": "OSPS-GV-02.01",
        "category": "Governance",
        "control_id": "OSPS-GV-02",
        "requirement_text": (
            "Project has public discussion mechanisms "
            "(issues or discussions enabled)."
        ),
    },
    {
        "requirement_id": "OSPS-LE-02.01",
        "category": "Legal",
        "control_id": "OSPS-LE-02",
        "requirement_text": "Repository contains an OSI-approved license.",
    },
    {
        "requirement_id": "OSPS-LE-02.02",
        "category": "Legal",
        "control_id": "OSPS-LE-02",
        "requirement_text": "Released software assets have an OSI/FSF approved license.",
    },
    {
        "requirement_id": "OSPS-LE-03.01",
        "category": "Legal",
        "control_id": "OSPS-LE-03",
        "requirement_text": "License maintained in LICENSE file or similar.",
    },
    {
        "requirement_id": "OSPS-LE-03.02",
        "category": "Legal",
        "control_id": "OSPS-LE-03",
        "requirement_text": "License included in releases (LICENSE file exists in repo).",
    },
    {
        "requirement_id": "OSPS-QA-01.01",
        "category": "Quality",
        "control_id": "OSPS-QA-01",
        "requirement_text": "Source code repository is publicly readable at a static URL.",
    },
    {
        "requirement_id": "OSPS-QA-01.02",
        "category": "Quality",
        "control_id": "OSPS-QA-01",
        "requirement_text": (
            "Version control contains publicly readable record of all changes."
        ),
    },
    {
        "requirement_id": "OSPS-QA-02.01",
        "category": "Quality",
        "control_id": "OSPS-QA-02",
        "requirement_text": (
            "Repository contains a dependency list for direct dependencies."
        ),
    },
    {
        "requirement_id": "OSPS-QA-05.01",
        "category": "Quality",
        "control_id": "OSPS-QA-05",
        "requirement_text": "VCS does not contain generated executable artifacts.",
    },
    {
        "requirement_id": "OSPS-QA-05.02",
        "category": "Quality",
        "control_id": "OSPS-QA-05",
        "requirement_text": "VCS does not contain unreviewable binary artifacts.",
    },
]

M1_REQUIREMENT_IDS: list[str] = [r["requirement_id"] for r in M1_REQUIREMENTS]

TOTAL_M1_REQUIREMENTS: int = len(M1_REQUIREMENTS)

M1_REQUIREMENTS_BY_LEVEL: dict[str, list[dict]] = {
    "Maturity Level 1": M1_REQUIREMENTS,
}
