"""Consumer contract tests - verifies contract generation."""
import pytest
import json
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "services" / "order_service"))
from consumer_contract import generate_contract


class TestConsumerContract:
    def test_contract_generation(self):
        """Test that a valid contract file is generated."""
        path = generate_contract()
        assert os.path.exists(path)
        
        with open(path) as f:
            contract = json.load(f)
        
        assert contract["consumer"]["name"] == "OrderService"
        assert contract["provider"]["name"] == "UserService"
        assert len(contract["interactions"]) >= 1
    
    def test_contract_has_required_fields(self):
        """Test that the contract specifies required response fields."""
        path = generate_contract()
        with open(path) as f:
            contract = json.load(f)
        
        # First interaction should define expected body
        interaction = contract["interactions"][0]
        body = interaction["response"]["body"]
        assert "id" in body
        assert "name" in body
        assert "email" in body
    
    def test_contract_specifies_endpoints(self):
        """Test that the contract specifies correct endpoints."""
        path = generate_contract()
        with open(path) as f:
            contract = json.load(f)
        
        paths = [i["request"]["path"] for i in contract["interactions"]]
        assert any("/users/" in p for p in paths)
    
    def test_contract_specifies_methods(self):
        """Test that the contract specifies HTTP methods."""
        path = generate_contract()
        with open(path) as f:
            contract = json.load(f)
        
        for interaction in contract["interactions"]:
            assert "method" in interaction["request"]
            assert interaction["request"]["method"] == "GET"
