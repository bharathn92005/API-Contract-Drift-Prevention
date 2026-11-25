"""Integration tests - test services and verification end-to-end."""
import pytest
import subprocess
import sys
import time
import httpx
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(PROJECT_ROOT / "contract_platform"))
from verification.verify_provider import run_verification


@pytest.fixture(scope="module")
def user_service():
    """Start user service for integration tests."""
    proc = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=str(PROJECT_ROOT / "services" / "user_service"),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env={**os.environ, "USER_SERVICE_PORT": "8011"}
    )
    time.sleep(2)
    yield proc
    proc.terminate()
    proc.wait()


@pytest.fixture(scope="module")
def services_cluster(user_service):
    """Start user service and order service together for inter-service integration tests."""
    order_env = {
        **os.environ,
        "ORDER_SERVICE_PORT": "8012",
        "USER_SERVICE_URL": "http://localhost:8011",
    }
    order_proc = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=str(PROJECT_ROOT / "services" / "order_service"),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env=order_env
    )
    time.sleep(2)
    yield {"user_port": "8011", "order_port": "8012"}
    order_proc.terminate()
    order_proc.wait()


class TestUserServiceIntegration:
    def test_health(self, user_service):
        resp = httpx.get("http://localhost:8011/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
    
    def test_get_user(self, user_service):
        resp = httpx.get("http://localhost:8011/users/101")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == 101
        assert data["name"] == "Rahul"
        assert data["email"] == "rahul@example.com"
    
    def test_user_not_found(self, user_service):
        resp = httpx.get("http://localhost:8011/users/999")
        assert resp.status_code == 404
    
    def test_get_user_response_structure(self, user_service):
        resp = httpx.get("http://localhost:8011/users/101")
        data = resp.json()
        assert isinstance(data["id"], int)
        assert isinstance(data["name"], str)
        assert isinstance(data["email"], str)


class TestOrderServiceIntegration:
    def test_order_service_health(self, services_cluster):
        order_port = services_cluster["order_port"]
        resp = httpx.get(f"http://localhost:{order_port}/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
        assert resp.json()["service"] == "order-service"

    def test_order_service_fetches_user_successfully(self, services_cluster):
        """Order service calls User service and combines order + user data."""
        order_port = services_cluster["order_port"]
        resp = httpx.get(f"http://localhost:{order_port}/orders/5001")
        assert resp.status_code == 200
        data = resp.json()
        assert data["order_id"] == 5001
        assert data["product"] == "Laptop"
        assert data["quantity"] == 1
        assert "user" in data
        assert data["user"]["id"] == 101
        assert data["user"]["name"] == "Rahul"
        assert data["user"]["email"] == "rahul@example.com"

    def test_order_not_found(self, services_cluster):
        order_port = services_cluster["order_port"]
        resp = httpx.get(f"http://localhost:{order_port}/orders/99999")
        assert resp.status_code == 404


class TestContractVerificationIntegration:
    def test_normal_verification_passes(self, user_service):
        """Verify that normal service passes contract verification."""
        contract_path = str(PROJECT_ROOT / "contracts" / "orderservice-userservice.json")
        
        # Generate contract if missing
        if not os.path.exists(contract_path):
            sys.path.insert(0, str(PROJECT_ROOT / "services" / "order_service"))
            from consumer_contract import generate_contract
            generate_contract()
        
        report = run_verification(contract_path, "http://localhost:8011")
        assert report["overall_status"] == "PASSED"
        assert report["total_breaking_changes"] == 0
