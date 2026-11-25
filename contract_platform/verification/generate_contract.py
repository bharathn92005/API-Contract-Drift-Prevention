import json
import os
from pathlib import Path

# Define expected interaction for GET /users/{user_id}
contract = {
    "consumer": {"name": "OrderService"},
    "provider": {"name": "UserService"},
    "interactions": [
        {
            "description": "a request for user 101",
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
        }
    ],
    "metadata": {
        "pactSpecification": {"version": "3.0.0"}
    }
}

contracts_dir = Path(__file__).resolve().parents[2] / "contracts"
contracts_dir.mkdir(parents=True, exist_ok=True)
contract_path = contracts_dir / "order_service_user_service.json"
with contract_path.open("w", encoding="utf-8") as f:
    json.dump(contract, f, indent=2)
print(f"Contract written to {contract_path}")
