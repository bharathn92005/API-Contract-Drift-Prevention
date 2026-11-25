"""Unit tests for platform backend API."""
import pytest
import sys
import os
from pathlib import Path
from fastapi.testclient import TestClient

# Ensure database models and backend are in path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "contract_platform"))

from backend.api import app
from database.models import init_db, SessionLocal, Service, VerificationRun, BreakingChange, Base, engine

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    session = SessionLocal()
    # Add a mock verification run and breaking change if needed
    if session.query(VerificationRun).filter(VerificationRun.verification_id == "VER-API-TEST").count() == 0:
        run = VerificationRun(
            verification_id="VER-API-TEST",
            consumer_name="OrderService",
            provider_name="UserService",
            endpoint="GET /users/{user_id}",
            status="PASSED",
            contract_version="1.0.0"
        )
        session.add(run)
        session.commit()
    session.close()
    yield

def test_backend_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["service"] == "contract-platform"

def test_list_services():
    resp = client.get("/api/services")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    service_names = [s["name"] for s in data]
    assert "UserService" in service_names
    assert "OrderService" in service_names

def test_list_verifications():
    resp = client.get("/api/verifications")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1

def test_get_verification_by_id():
    resp = client.get("/api/verifications/VER-API-TEST")
    assert resp.status_code == 200
    data = resp.json()
    assert data["verification_id"] == "VER-API-TEST"
    assert data["consumer_name"] == "OrderService"

def test_get_nonexistent_verification():
    resp = client.get("/api/verifications/VER-NON-EXISTENT")
    assert resp.status_code == 404

def test_get_stats():
    resp = client.get("/api/stats")
    assert resp.status_code == 200
    stats = resp.json()
    assert "total_verifications" in stats
    assert "passed" in stats
    assert "failed" in stats
    assert "breaking_changes" in stats
    assert "pass_rate" in stats
