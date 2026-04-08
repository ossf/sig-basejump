"""Auto-check for OSPS-QA-05.02: No unreviewable binary artifacts in VCS.

Requirement: While active, the version control system MUST NOT contain
unreviewable binary artifacts.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase


class BinaryArtifactEvaluation(TypedDict):
    """Typed evaluation record for binary artifact findings."""

    insufficient_tree_data: bool
    problematic_count: int
    problematic_examples: list[str]
    allowed_doc_binary_count: int
    allowed_doc_binary_examples: list[str]


class OspsQa0502Check(AssessmentCheckBase):
    """Check for OSPS-QA-05.02: No unreviewable binary artifacts in VCS.

    Scans versioned files for binary types not reviewable in standard diff viewers.
    Allows common binary asset types (images, documents, audio/video, fonts).
    """

    requirement_id = "OSPS-QA-05.02"
    description = "VCS does not contain unreviewable binary artifacts."
    data_sources_required = ("github",)

    # Binary file extensions that are commonly not reviewable in text diffs.
    DIFF_UNFRIENDLY_BINARY_EXTENSIONS = {
        # Archives
        ".zip",
        ".tar",
        ".gz",
        ".tgz",
        ".bz2",
        ".xz",
        ".7z",
        ".rar",
        # Databases
        ".db",
        ".sqlite",
        ".sqlite3",
        # Compiled/binary
        ".bin",
        ".dat",
        ".pak",
        ".wasm",
        # Object files and libraries
        ".o",
        ".obj",
        ".a",
        ".lib",
        ".so",
        ".dll",
        ".dylib",
        # Executables (non-script)
        ".exe",
        ".com",
        ".msi",
    }

    # Commonly expected binary assets that are exempt for this requirement.
    ALLOWED_COMMON_BINARY_EXTENSIONS = {
        # Images
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".svg",
        ".ico",
        ".webp",
        ".bmp",
        ".tif",
        ".tiff",
        # Documents
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ppt",
        ".pptx",
        ".odt",
        ".ods",
        ".odp",
        # Audio / music
        ".mp3",
        ".wav",
        ".ogg",
        ".flac",
        ".aac",
        ".m4a",
        # Video
        ".mp4",
        ".mov",
        ".avi",
        ".mkv",
        ".webm",
        # Fonts
        ".ttf",
        ".otf",
        ".woff",
        ".woff2",
    }

    def _build_binary_artifact_evaluation(
        self,
        *,
        insufficient_tree_data: bool,
        problematic_count: int,
        problematic_examples: list[str],
        allowed_doc_binary_count: int,
        allowed_doc_binary_examples: list[str],
    ) -> BinaryArtifactEvaluation:
        """Build a typed binary-artifact evaluation record."""
        return {
            "insufficient_tree_data": insufficient_tree_data,
            "problematic_count": problematic_count,
            "problematic_examples": problematic_examples,
            "allowed_doc_binary_count": allowed_doc_binary_count,
            "allowed_doc_binary_examples": allowed_doc_binary_examples,
        }

    def _record_insufficient_tree_data(self) -> None:
        """Store a skipped-state evaluation when repository tree input is unavailable."""
        self.last_binary_artifact_evaluation = self._build_binary_artifact_evaluation(
            insufficient_tree_data=True,
            problematic_count=0,
            problematic_examples=[],
            allowed_doc_binary_count=0,
            allowed_doc_binary_examples=[],
        )

    def _extract_extension(self, path: str) -> str:
        """Return a lowercase extension for binary-artifact classification."""
        if "." not in path:
            return ""
        return "." + path.rsplit(".", 1)[1]

    def _classify_binary_artifacts(
        self, tree: list[dict]
    ) -> tuple[list[str], list[str]]:
        """Scan blob paths and separate disallowed binaries from allowed assets."""
        problematic_binaries: list[str] = []
        reviewed_but_allowed: list[str] = []

        for item in tree:
            if item.get("type") != "blob":
                continue

            path = item["path"].lower()
            extension = self._extract_extension(path)

            if extension in self.ALLOWED_COMMON_BINARY_EXTENSIONS:
                reviewed_but_allowed.append(item["path"])
                continue

            if extension in self.DIFF_UNFRIENDLY_BINARY_EXTENSIONS:
                problematic_binaries.append(item["path"])

        return problematic_binaries, reviewed_but_allowed

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute the automated check for unreviewable binaries.

        Inputs:
            - context: RepositoryAssessmentInput with repo_tree
        Outputs:
            - True if no unreviewable binaries found
            - False if unreviewable binaries found
            - None if no data available
        """
        repo_tree = context.repo_tree

        if not repo_tree or not repo_tree.get("tree"):
            self._record_insufficient_tree_data()
            return None

        tree = repo_tree["tree"]
        problematic_binaries, reviewed_but_allowed = self._classify_binary_artifacts(
            tree
        )

        self.last_binary_artifact_evaluation = self._build_binary_artifact_evaluation(
            insufficient_tree_data=False,
            problematic_count=len(problematic_binaries),
            problematic_examples=problematic_binaries[:10],
            allowed_doc_binary_count=len(reviewed_but_allowed),
            allowed_doc_binary_examples=reviewed_but_allowed[:10],
        )

        # Pass if no problematic binaries found
        return len(problematic_binaries) == 0

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build reason for OSPS-QA-05.02 unreviewable binary artifacts check.

        Inputs:
            - context: RepositoryAssessmentInput (unused, evidence is on self)
            - result: Check outcome
        Outputs:
            - Human-readable reason string
        """
        binary_eval = cast(
            BinaryArtifactEvaluation,
            getattr(
                self,
                "last_binary_artifact_evaluation",
                self._build_binary_artifact_evaluation(
                    insufficient_tree_data=True,
                    problematic_count=0,
                    problematic_examples=[],
                    allowed_doc_binary_count=0,
                    allowed_doc_binary_examples=[],
                ),
            ),
        )
        problematic_count = binary_eval["problematic_count"]
        allowed_doc_count = binary_eval["allowed_doc_binary_count"]
        examples = binary_eval["problematic_examples"]

        if result is None:
            return "Skipped because repository tree data was unavailable."

        if result is True:
            return (
                "Passed because no unreviewable binary artifacts were detected "
                f"(allowed_doc_binaries={allowed_doc_count})."
            )

        example_text = f" Example flagged path: {examples[0]}." if examples else ""
        return (
            "Failed because potentially unreviewable binary artifacts were detected "
            f"(problematic_count={problematic_count}, allowed_doc_binaries={allowed_doc_count})."
            f"{example_text}"
        )
