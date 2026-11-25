"""Unit tests for database operations."""
import pytest
import sys
import os
from pathlib import Path
from datetime import datetime

# Use in-memory database for tests
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "contract_platform"))
from database.models import init_db, SessionLocal, Base, engine, Service, VerificationRun, BreakingChange


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


class TestDatabase:
    def test_create_service(self):
        db = SessionLocal()
        try:
            svc = Service(name="TestService", service_type="provider", base_url="http://localhost:9999")
            db.add(svc)
            db.commit()
            assert svc.id is not None
            fetched = db.query(Service).filter(Service.name == "TestService").first()
            assert fetched is not None
            assert fetched.service_type == "provider"
        finally:
            db.close()
    
    def test_create_verification_run(self):
        db = SessionLocal()
        try:
            run = VerificationRun(
                verification_id="VER-TEST-001",
                consumer_name="OrderService",
                provider_name="UserService",
                endpoint="GET /users/{user_id}",
                status="PASSED",
                contract_version="1.0.0"
            )
            db.add(run)
            db.commit()
            assert run.id is not None
        finally:
            db.close()
    
    def test_create_breaking_change(self):
        db = SessionLocal()
        try:
            run = VerificationRun(
                verification_id="VER-TEST-002",
                consumer_name="OrderService",
                provider_name="UserService",
                status="FAILED"
            )
            db.add(run)
            db.flush()
            
            change = BreakingChange(
                verification_run_id=run.id,
                change_type="REQUIRED_FIELD_REMOVED",
                description="Field email was removed",
                severity="CRITICAL",
                affected_endpoint="/users/101"
            )
            db.add(change)
            db.commit()
            
            fetched = db.query(BreakingChange).filter(BreakingChange.verification_run_id == run.id).all()
            assert len(fetched) == 1
            assert fetched[0].change_type == "REQUIRED_FIELD_REMOVED"
        finally:
            db.close()
    
    def test_verification_run_relationship(self):
        db = SessionLocal()
        try:
            run = VerificationRun(
                verification_id="VER-TEST-003",
                consumer_name="Consumer",
                provider_name="Provider",
                status="FAILED"
            )
            db.add(run)
            db.flush()
            
            for i in range(3):
                db.add(BreakingChange(
                    verification_run_id=run.id,
                    change_type=f"CHANGE_{i}",
                    description=f"Change {i}"
                ))
            db.commit()
            
            fetched = db.query(VerificationRun).filter(
                VerificationRun.verification_id == "VER-TEST-003"
            ).first()
            assert len(fetched.breaking_changes) == 3
        finally:
            db.close()
