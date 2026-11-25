"""Unit tests for the contract verification engine."""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "contract_platform"))
from verification.verify_provider import compare_bodies, verify_interaction


class TestCompareBody:
    def test_identical_bodies_pass(self):
        result = {"breaking_changes": [], "compatible_changes": []}
        expected = {"id": 1, "name": "Test", "email": "test@test.com"}
        actual = {"id": 1, "name": "Test", "email": "test@test.com"}
        compare_bodies(expected, actual, "", result)
        assert len(result["breaking_changes"]) == 0
    
    def test_missing_field_detected(self):
        result = {"breaking_changes": [], "compatible_changes": []}
        expected = {"id": 1, "name": "Test", "email": "test@test.com"}
        actual = {"id": 1, "name": "Test"}  # email removed
        compare_bodies(expected, actual, "", result)
        assert len(result["breaking_changes"]) == 1
        assert result["breaking_changes"][0]["type"] == "REQUIRED_FIELD_REMOVED"
    
    def test_extra_field_is_compatible(self):
        result = {"breaking_changes": [], "compatible_changes": []}
        expected = {"id": 1, "name": "Test"}
        actual = {"id": 1, "name": "Test", "phone": "123"}  # extra field
        compare_bodies(expected, actual, "", result)
        assert len(result["breaking_changes"]) == 0
        assert len(result["compatible_changes"]) == 1
        assert result["compatible_changes"][0]["type"] == "OPTIONAL_FIELD_ADDED"
    
    def test_type_change_detected(self):
        result = {"breaking_changes": [], "compatible_changes": []}
        expected = {"id": 1}
        actual = {"id": "one"}  # type changed int -> str
        compare_bodies(expected, actual, "", result)
        assert len(result["breaking_changes"]) == 1
        assert result["breaking_changes"][0]["type"] == "FIELD_TYPE_CHANGED"
    
    def test_structure_change_detected(self):
        result = {"breaking_changes": [], "compatible_changes": []}
        expected = {"user": {"id": 1}}
        actual = {"user": "flat_string"}  # object -> string
        compare_bodies(expected, actual, "", result)
        assert len(result["breaking_changes"]) == 1
        assert result["breaking_changes"][0]["type"] == "RESPONSE_STRUCTURE_CHANGED"
    
    def test_multiple_breaking_changes(self):
        result = {"breaking_changes": [], "compatible_changes": []}
        expected = {"id": 1, "name": "Test", "email": "test@test.com"}
        actual = {"user_id": 1, "full_name": "Test"}  # all fields renamed/removed
        compare_bodies(expected, actual, "", result)
        assert len(result["breaking_changes"]) == 3  # id, name, email missing
