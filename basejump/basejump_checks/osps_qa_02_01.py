"""Auto-check for OSPS-QA-02.01: Dependency list exists.

Requirement: When the package management system supports it, the source code repository
MUST contain a dependency list that accounts for the direct language dependencies.
"""

from typing import TypedDict, cast

from . import RepositoryAssessmentInput, AssessmentCheckBase


class DependencyListEvaluation(TypedDict):
    """Typed evaluation record for dependency-list evidence."""

    insufficient_data: bool
    significant_languages: list[str]
    required_languages: list[str]
    satisfied_languages: list[str]
    missing_languages: list[str]
    matched_files: dict[str, str]


class OspsQa0201Check(AssessmentCheckBase):
    """Check for OSPS-QA-02.01: Dependency list exists.

    Maps significant repository languages to expected dependency files and
    verifies each supported language has evidence of a direct dependency list.
    """

    requirement_id = "OSPS-QA-02.01"
    description = "Repository contains a dependency list for direct dependencies."
    data_sources_required = ("github", "github_repo_metadata")

    # Mapping of languages to their common dependency files (lowercase)
    LANGUAGE_DEPENDENCY_FILES = {
        "Python": [
            "requirements.txt",
            "pyproject.toml",
            "setup.py",
            "pipfile",
            "poetry.lock",
        ],
        "JavaScript": ["package.json"],
        "TypeScript": ["package.json"],
        "Ruby": ["gemfile"],
        "Java": ["pom.xml", "build.gradle", "build.gradle.kts"],
        "Kotlin": ["pom.xml", "build.gradle", "build.gradle.kts"],
        "Go": ["go.mod"],
        "Rust": ["cargo.toml"],
        "PHP": ["composer.json"],
        "C#": ["packages.config"],
        "Swift": ["package.swift", "podfile"],
        "Objective-C": ["podfile", "cartfile"],
        "Scala": ["build.sbt", "pom.xml"],
        "Elixir": ["mix.exs"],
        "Haskell": ["stack.yaml"],
        "Perl": ["cpanfile", "makefile.pl"],
        "R": ["description"],
        "Julia": ["project.toml"],
        "Dart": ["pubspec.yaml"],
    }

    # File extensions that indicate dependency files
    DEPENDENCY_EXTENSIONS = {".gemspec", ".csproj", ".cabal"}

    # Languages that typically don't have standard dependency management
    LANGUAGES_WITHOUT_DEPS = {
        "C",
        "C++",
        "Assembly",
        "Shell",
        "Makefile",
        "CMake",
        "HTML",
        "CSS",
        "SCSS",
        "Sass",
        "Less",
        "Batchfile",
        "PowerShell",
        "Dockerfile",
        "Jupyter Notebook",
        "Rich Text Format",
        "POV-Ray SDL",
        "Yacc",
        "TSQL",
    }

    def _build_dependency_list_evaluation(
        self,
        *,
        insufficient_data: bool,
        significant_languages: list[str],
        required_languages: list[str],
        satisfied_languages: list[str],
        missing_languages: list[str],
        matched_files: dict[str, str],
    ) -> DependencyListEvaluation:
        """Build a typed dependency-list evaluation record."""
        return {
            "insufficient_data": insufficient_data,
            "significant_languages": significant_languages,
            "required_languages": required_languages,
            "satisfied_languages": satisfied_languages,
            "missing_languages": missing_languages,
            "matched_files": matched_files,
        }

    def _record_insufficient_dependency_data(self) -> None:
        """Store a skipped-state evaluation when language or tree inputs are unavailable."""
        self.last_dependency_list_evaluation = self._build_dependency_list_evaluation(
            insufficient_data=True,
            significant_languages=[],
            required_languages=[],
            satisfied_languages=[],
            missing_languages=[],
            matched_files={},
        )

    def _collect_repo_blob_paths(self, repo_tree: dict | None) -> list[str]:
        """Filter tree entries to file blobs and normalize paths for matching."""
        all_files: list[str] = []
        if repo_tree and repo_tree.get("tree"):
            for item in repo_tree["tree"]:
                if item.get("type") == "blob":
                    all_files.append(item["path"].lower())
        return all_files

    def _get_significant_languages(self, languages: dict[str, int]) -> list[str]:
        """Select repository languages meeting the 5% significance threshold."""
        total_bytes = sum(languages.values())
        if total_bytes <= 0:
            return []
        return [
            lang for lang, bytes_ in languages.items() if bytes_ / total_bytes >= 0.05
        ]

    def _evaluate_required_languages(
        self,
        significant_languages: list[str],
        file_paths: list[str],
    ) -> tuple[list[str], list[str], list[str], dict[str, str]]:
        """Separate required, satisfied, and missing languages from detected files."""
        required_languages: list[str] = []
        satisfied_languages: list[str] = []
        missing_languages: list[str] = []
        matched_files: dict[str, str] = {}

        for lang in significant_languages:
            if lang in self.LANGUAGES_WITHOUT_DEPS:
                continue
            if lang not in self.LANGUAGE_DEPENDENCY_FILES:
                continue

            required_languages.append(lang)
            has_dep_file, matched_path = self._language_has_dependency_file(
                lang, file_paths
            )
            if has_dep_file:
                satisfied_languages.append(lang)
                if matched_path:
                    matched_files[lang] = matched_path
                continue
            missing_languages.append(lang)

        return (
            required_languages,
            satisfied_languages,
            missing_languages,
            matched_files,
        )

    def _language_has_dependency_file(
        self,
        language: str,
        file_paths: list[str],
    ) -> tuple[bool, str | None]:
        """Match known dependency filenames/extensions for one language."""
        dep_files = self.LANGUAGE_DEPENDENCY_FILES.get(language, [])

        for path in file_paths:
            filename = path.split("/")[-1]
            if any(filename == dep_file for dep_file in dep_files):
                return True, path

        for path in file_paths:
            if any(path.endswith(ext) for ext in self.DEPENDENCY_EXTENSIONS):
                return True, path

        return False, None

    def check(self, context: RepositoryAssessmentInput) -> bool | None:
        """Execute the automated check for dependency list.

        Inputs:
            - context: RepositoryAssessmentInput with languages and repo_tree
        Outputs:
            - True if all supported significant languages have dependency lists
            - False if any supported significant language lacks dependency list
            - None if no data or language doesn't need deps
        """
        languages = context.languages
        repo_tree = context.repo_tree

        if not languages:
            self._record_insufficient_dependency_data()
            return None

        all_files = self._collect_repo_blob_paths(repo_tree)

        if not all_files:
            self._record_insufficient_dependency_data()
            return None

        significant_languages = self._get_significant_languages(languages)
        if not significant_languages:
            self._record_insufficient_dependency_data()
            return None

        (
            required_languages,
            satisfied_languages,
            missing_languages,
            matched_files,
        ) = self._evaluate_required_languages(significant_languages, all_files)

        self.last_dependency_list_evaluation = self._build_dependency_list_evaluation(
            insufficient_data=False,
            significant_languages=significant_languages,
            required_languages=required_languages,
            satisfied_languages=satisfied_languages,
            missing_languages=missing_languages,
            matched_files=matched_files,
        )

        if not required_languages:
            return True

        return len(missing_languages) == 0

    def build_reason(
        self, context: RepositoryAssessmentInput, result: bool | None
    ) -> str:
        """Build evidence-based reason for QA-02.01 dependency list check.

        Inputs:
            - context: RepositoryAssessmentInput (unused, evidence stored on instance)
            - result: Check outcome
        Outputs:
            - Human-readable reason string with language/file evidence
        """
        ev = cast(
            DependencyListEvaluation,
            getattr(
                self,
                "last_dependency_list_evaluation",
                self._build_dependency_list_evaluation(
                    insufficient_data=True,
                    significant_languages=[],
                    required_languages=[],
                    satisfied_languages=[],
                    missing_languages=[],
                    matched_files={},
                ),
            ),
        )
        if result is True:
            satisfied = ev["satisfied_languages"]
            matched = ev["matched_files"]
            if satisfied:
                details = ", ".join(
                    f"{lang} ({matched[lang]})" if lang in matched else lang
                    for lang in satisfied
                )
                return f"Passed — dependency list evidence found for: {details}."
            return (
                "Passed — no languages requiring dependency management were detected."
            )
        if result is False:
            missing = ev["missing_languages"]
            return "Failed — no dependency list evidence for: " f"{', '.join(missing)}."
        return "Skipped — language or repository tree data was unavailable."
