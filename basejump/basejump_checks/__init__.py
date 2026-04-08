"""Public package interface for BaseJump check implementations.

This module exists so other code can import common check primitives from
``basejump.checks`` directly, instead of importing from internal module paths.

Exports:
- RepositoryAssessmentInput: Shared runtime data passed into every automated check for a single repository scan.
- AssessmentCheckBase: Abstract check interface that every automated requirement check implements.

CalledBy:
- Any module that imports ``basejump.checks``.

Academic Explanation:
This module serves as the public interface for all check implementations in the BaseJump tool and
removes the need for other code to know about internal module paths explicitly.
"""

from .repository_assessment_input import RepositoryAssessmentInput
from .assessment_check_base import AssessmentCheckBase

# Shared approved-license set used by LE-02.01 and LE-02.02.
OSI_LICENSES: frozenset[str] = frozenset(
    {
        "mit",
        "apache-2.0",
        "gpl-3.0",
        "gpl-2.0",
        "lgpl-3.0",
        "lgpl-2.1",
        "bsd-3-clause",
        "bsd-2-clause",
        "mpl-2.0",
        "epl-2.0",
        "agpl-3.0",
        "unlicense",
        "isc",
        "artistic-2.0",
        "osl-3.0",
        "ms-pl",
        "ncsa",
        "ecl-2.0",
        "eupl-1.2",
        "wtfpl",
        "cc0-1.0",
        "0bsd",
        "zlib",
        "bsl-1.0",
    }
)

__all__ = ["RepositoryAssessmentInput", "AssessmentCheckBase", "OSI_LICENSES"]
