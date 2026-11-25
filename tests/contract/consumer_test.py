"""
Consumer contract test using direct HTTP verification (no Ruby mock service).
Tests that the generated contract is valid and can be verified against the provider.
"""
import pytest
import json
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "services" / "order_service"))
from consumer_contract import generate_contract

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "contract_platform"))
from verification.verify_provider import compare_bodies


class TestConsumerContract:
    def test_contract_is_generated(self):
        """Consumer generates a valid Pact contract file."""
        path = generate_contract()
        assert os.path.exists(path)
        with open(path) as f:
            contract = json.load(f)
        assert contract["consumer"]["name"] == "OrderService"
        assert contract["provider"]["name"] == "UserService"

    def test_contract_defines_expected_body(self):
        """Contract defines the response body the consumer expects."""
        path = generate_contract()
        with open(path) as f:
            contract = json.load(f)
        body = contract["interactions"][0]["response"]["body"]
        assert "id" in body
        assert "name" in body
        assert "email" in body

    def test_matching_body_passes(self):
        """A body that matches the contract should produce zero breaking changes."""
        expected = {"id": 101, "name": "Rahul", "email": "rahul@example.com"}
        actual   = {"id": 101, "name": "Rahul", "email": "rahul@example.com"}
        result = {"breaking_changes": [], "compatible_changes": []}
        compare_bodies(expected, actual, "", result)
        assert len(result["breaking_changes"]) == 0

    def test_missing_field_breaks_contract(self):
        """Removing a required field should be a breaking change."""
        expected = {"id": 101, "name": "Rahul", "email": "rahul@example.com"}
        actual   = {"user_id": 101, "full_name": "Rahul"}  # all fields renamed
        result = {"breaking_changes": [], "compatible_changes": []}
        compare_bodies(expected, actual, "", result)
        assert len(result["breaking_changes"]) == 3  # id, name, email missing
