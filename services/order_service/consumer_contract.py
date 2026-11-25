"""
Consumer Contract Generator for Order Service.
Generates a Pact-compatible contract JSON file that defines what the Order Service
expects from the User Service API.
"""
import json
import os
from pathlib import Path
from datetime import datetime

def generate_contract():
    """Generate a Pact v3 compatible consumer contract."""
    contract = {
        "consumer": {"name": "OrderService"},
        "provider": {"name": "UserService"},
        "interactions": [
            {
                "description": "a request for user 101",
                "providerState": "User 101 exists",
                "request": {
                    "method": "GET",
                    "path": "/users/101"
                },
                "response": {
                    "status": 200,
                    "headers": {"Content-Type": "application/json"},
                    "body": {
                        "id": 101,
                        "name": "Rahul",
                        "email": "rahul@example.com"
                    }
                }
            },
            {
                "description": "a request for user that does not exist",
                "providerState": "User 999 does not exist",
                "request": {
                    "method": "GET",
                    "path": "/users/999"
                },
                "response": {
                    "status": 404,
                    "headers": {"Content-Type": "application/json"},
                    "body": {
                        "detail": "User 999 not found"
                    }
                }
            }
        ],
        "metadata": {
            "pactSpecification": {"version": "3.0.0"},
            "generated_at": datetime.utcnow().isoformat(),
            "consumer_version": "1.0.0"
        }
    }
    
    contracts_dir = Path(__file__).resolve().parents[2] / "contracts"
    contracts_dir.mkdir(parents=True, exist_ok=True)
    contract_path = contracts_dir / "orderservice-userservice.json"
    
    with open(contract_path, "w", encoding="utf-8") as f:
        json.dump(contract, f, indent=2)
    
    print(f"Contract written to {contract_path}")
    return str(contract_path)

if __name__ == "__main__":
    generate_contract()
