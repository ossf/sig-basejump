"""Tests for check registry and scope constants."""

import unittest

from basejump.assessor.scope import (
    M1_REQUIREMENT_IDS,
    M1_REQUIREMENTS_BY_LEVEL,
    TOTAL_M1_REQUIREMENTS,
)
from basejump.basejump_checks.registry import (
    CHECK_CLASS_MAP,
    get_check_instance,
    load_registry,
)
from basejump.basejump_checks.assessment_check_base import AssessmentCheckBase


class ScopeConstantsTests(unittest.TestCase):
    """Tests for scope.py constants."""

    def test_total_matches_list_length(self) -> None:
        """TOTAL_M1_REQUIREMENTS equals len(M1_REQUIREMENT_IDS)."""
        self.assertEqual(TOTAL_M1_REQUIREMENTS, len(M1_REQUIREMENT_IDS))

    def test_requirements_by_level_contains_all_ids(self) -> None:
        """M1_REQUIREMENTS_BY_LEVEL has an entry for each requirement ID."""
        level_reqs = M1_REQUIREMENTS_BY_LEVEL["Maturity Level 1"]
        ids_in_level = [r["requirement_id"] for r in level_reqs]
        self.assertEqual(ids_in_level, M1_REQUIREMENT_IDS)

    def test_requirements_have_metadata(self) -> None:
        """Every requirement has non-empty category, control_id, requirement_text."""
        for req in M1_REQUIREMENTS_BY_LEVEL["Maturity Level 1"]:
            req_id = req["requirement_id"]
            self.assertTrue(req["category"], f"{req_id} missing category")
            self.assertTrue(req["control_id"], f"{req_id} missing control_id")
            self.assertTrue(
                req["requirement_text"], f"{req_id} missing requirement_text"
            )


class RegistryTests(unittest.TestCase):
    """Tests for registry.py."""

    def test_registry_matches_scope(self) -> None:
        """Every scope requirement ID has a registered check class."""
        registry = load_registry()
        for req_id in M1_REQUIREMENT_IDS:
            self.assertIn(req_id, registry, f"{req_id} missing from registry")

    def test_check_class_map_matches_load_registry(self) -> None:
        """load_registry returns the same dict as CHECK_CLASS_MAP."""
        self.assertIs(load_registry(), CHECK_CLASS_MAP)

    def test_get_check_instance_returns_checker(self) -> None:
        """get_check_instance returns an AssessmentCheckBase for valid ID."""
        instance = get_check_instance("OSPS-QA-01.01")
        self.assertIsInstance(instance, AssessmentCheckBase)

    def test_get_check_instance_returns_none_for_unknown(self) -> None:
        """get_check_instance returns None for unregistered ID."""
        self.assertIsNone(get_check_instance("OSPS-XX-99.99"))
