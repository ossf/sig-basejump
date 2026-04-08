"""Auto-check registry: maps requirement IDs to check classes.

How to add a new check:
1. Create a new check module with an AssessmentCheckBase subclass.
2. Import the class here.
3. Add one entry to CHECK_CLASS_MAP.
4. Add or update tests.
"""

from functools import lru_cache
from typing import Dict, Type

from . import AssessmentCheckBase
from .osps_br_03_01 import OspsBr0301Check
from .osps_br_03_02 import OspsBr0302Check
from .osps_gv_02_01 import OspsGv0201Check
from .osps_le_02_01 import OspsLe0201Check
from .osps_le_02_02 import OspsLe0202Check
from .osps_le_03_01 import OspsLe0301Check
from .osps_le_03_02 import OspsLe0302Check
from .osps_qa_01_01 import OspsQa0101Check
from .osps_qa_01_02 import OspsQa0102Check
from .osps_qa_02_01 import OspsQa0201Check
from .osps_qa_05_01 import OspsQa0501Check
from .osps_qa_05_02 import OspsQa0502Check


CHECK_CLASS_MAP: Dict[str, Type[AssessmentCheckBase]] = {
    "OSPS-BR-03.01": OspsBr0301Check,
    "OSPS-BR-03.02": OspsBr0302Check,
    "OSPS-GV-02.01": OspsGv0201Check,
    "OSPS-LE-02.01": OspsLe0201Check,
    "OSPS-LE-02.02": OspsLe0202Check,
    "OSPS-LE-03.01": OspsLe0301Check,
    "OSPS-LE-03.02": OspsLe0302Check,
    "OSPS-QA-01.01": OspsQa0101Check,
    "OSPS-QA-01.02": OspsQa0102Check,
    "OSPS-QA-02.01": OspsQa0201Check,
    "OSPS-QA-05.01": OspsQa0501Check,
    "OSPS-QA-05.02": OspsQa0502Check,
}


@lru_cache(maxsize=None)
def load_registry() -> Dict[str, Type[AssessmentCheckBase]]:
    """Return the requirement_id -> check class mapping."""
    return CHECK_CLASS_MAP


def get_check_instance(requirement_id: str) -> AssessmentCheckBase | None:
    """Return an instantiated check for a requirement ID, or None."""
    check_class = load_registry().get(requirement_id)
    return check_class() if check_class else None
