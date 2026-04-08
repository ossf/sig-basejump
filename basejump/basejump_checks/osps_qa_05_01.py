"""Auto-check for OSPS-QA-05.01: No generated executables in VCS.

Requirement: While active, the version control system MUST NOT contain
generated executable artifacts.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase


class GeneratedExecutableEvaluation(TypedDict):
    """Typed evaluation record for generated executable artifact findings."""

    insufficient_tree_data: bool
    flagged_count: int
    flagged_examples: list[str]


class OspsQa0501Check(AssessmentCheckBase):
    """Check for OSPS-QA-05.01: No generated executables in VCS.

    Scans the repository tree for generated executable artifact extensions.
    """

    requirement_id = "OSPS-QA-05.01"
    description = "VCS does not contain generated executable artifacts."
    data_sources_required = ("github",)

    # Generated executable artifact extensions.
    EXECUTABLE_EXTENSIONS = {
        # Windows executables
        ".exe",
        ".dll",
        ".sys",
        ".ocx",
        ".scr",
        ".msi",
        ".com",
        # Linux/Unix binaries and packages
        ".elf",
        ".out",
        ".run",
        ".deb",
        ".rpm",
        ".apk",
        # Linux/Unix shared libraries and executables
        ".so",
        ".o",
        ".a",
        # macOS
        ".dylib",
        ".bundle",
        ".app",
        # Java
        ".class",
        ".jar",
        ".war",
        ".ear",
        # Python
        ".pyc",
        ".pyo",
        ".pyd",
        # Mobile / platform bundles
        ".ipa",
        ".xap",
        # Build outputs / distributables
        ".whl",
        # .NET
        ".nupkg",
    }

    # Internal paths excluded because they are not repository source content.
    EXCLUDED_PATHS = {
        "__pycache__/",
        ".git/",
    }

    def _build_generated_executable_evaluation(
        self,
        *,
        insufficient_tree_data: bool,
        flagged_count: int,
        flagged_examples: list[str],
    ) -> GeneratedExecutableEvaluation:
        """Build a typed generated-executable evaluation record."""
        return {
            "insufficient_tree_data": insufficient_tree_data,
            "flagged_count": flagged_count,
            "flagged_examples": flagged_examples,
        }

    def _record_insufficient_tree_data(self) -> None:
        """Store a skipped-state evaluation when tree inputs are unavailable."""
        self.last_generated_executable_evaluation = (
            self._build_generated_executable_evaluation(
                insufficient_tree_data=True,
                flagged_count=0,
                flagged_examples=[],
            )
        )

    def _find_generated_executables(self, tree: list[dict]) -> list[str]:
        """Scan blob paths for executable extensions outside excluded paths."""
        executables_found: list[str] = []
        for item in tree:
            if item.get("type") != "blob":
                continue

            path = item["path"].lower()
            if any(path.startswith(excl) for excl in self.EXCLUDED_PATHS):
                continue

            for ext in self.EXECUTABLE_EXTENSIONS:
                if path.endswith(ext):
                    executables_found.append(item["path"])
                    break
        return executables_found

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute the automated check for generated executables.

        Inputs:
            - context: RepositoryAssessmentInput with repo_tree
        Outputs:
            - True if no generated executables found
            - False if generated executables found
            - None if no data available
        """
        repo_tree = context.repo_tree

        if not repo_tree or not repo_tree.get("tree"):
            self._record_insufficient_tree_data()
            return None

        tree = repo_tree["tree"]
        executables_found = self._find_generated_executables(tree)

        self.last_generated_executable_evaluation = (
            self._build_generated_executable_evaluation(
                insufficient_tree_data=False,
                flagged_count=len(executables_found),
                flagged_examples=executables_found[:10],
            )
        )

        return len(executables_found) == 0

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build evidence-based reason for QA-05.01 generated executable check.

        Inputs:
            - context: RepositoryAssessmentInput (unused, evidence stored on instance)
            - result: Check outcome
        Outputs:
            - Human-readable reason string with flagged artifact evidence
        """
        ev = cast(
            GeneratedExecutableEvaluation,
            getattr(
                self,
                "last_generated_executable_evaluation",
                self._build_generated_executable_evaluation(
                    insufficient_tree_data=True,
                    flagged_count=0,
                    flagged_examples=[],
                ),
            ),
        )
        if result is True:
            return "Passed — no generated executable artifacts detected in the repository tree."
        if result is False:
            count = ev["flagged_count"]
            examples = ev["flagged_examples"]
            sample = ", ".join(examples[:5])
            return (
                f"Failed — {count} generated executable artifact(s) detected "
                f"(e.g. {sample})."
            )
        return "Skipped — repository tree data was unavailable."
