"""Platform Backend API — exposes verification results and triggers."""
import sys
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from database.models import init_db, SessionLocal, Service, VerificationRun, BreakingChange

init_db()
app = FastAPI(title="Contract Verification Platform API", version="1.0.0")


class ServiceOut(BaseModel):
    id: int
    name: str
    service_type: str
    base_url: Optional[str]
    api_version: Optional[str]
    class Config:
        from_attributes = True

class VerificationRunOut(BaseModel):
    id: int
    verification_id: str
    consumer_name: str
    provider_name: str
    endpoint: Optional[str]
    status: str
    contract_version: Optional[str]
    timestamp: Optional[datetime]
    class Config:
        from_attributes = True

class BreakingChangeOut(BaseModel):
    id: int
    change_type: str
    description: str
    severity: Optional[str]
    affected_endpoint: Optional[str]
    recommendation: Optional[str]
    detected_at: Optional[datetime]
    class Config:
        from_attributes = True


@app.get("/health")
def health():
    return {"status": "ok", "service": "contract-platform"}

@app.get("/api/services", response_model=List[ServiceOut])
def list_services():
    db = SessionLocal()
    try:
        return db.query(Service).all()
    finally:
        db.close()

@app.get("/api/verifications", response_model=List[VerificationRunOut])
def list_verifications():
    db = SessionLocal()
    try:
        return db.query(VerificationRun).order_by(VerificationRun.timestamp.desc()).all()
    finally:
        db.close()

@app.get("/api/verifications/{ver_id}", response_model=VerificationRunOut)
def get_verification(ver_id: str):
    db = SessionLocal()
    try:
        run = db.query(VerificationRun).filter(VerificationRun.verification_id == ver_id).first()
        if not run:
            raise HTTPException(status_code=404, detail="Verification run not found")
        return run
    finally:
        db.close()

@app.get("/api/breaking-changes", response_model=List[BreakingChangeOut])
def list_breaking_changes():
    db = SessionLocal()
    try:
        return db.query(BreakingChange).order_by(BreakingChange.detected_at.desc()).all()
    finally:
        db.close()

@app.get("/api/stats")
def get_stats():
    db = SessionLocal()
    try:
        total = db.query(VerificationRun).count()
        passed = db.query(VerificationRun).filter(VerificationRun.status == "PASSED").count()
        failed = db.query(VerificationRun).filter(VerificationRun.status == "FAILED").count()
        breaking = db.query(BreakingChange).count()
        return {
            "total_verifications": total,
            "passed": passed,
            "failed": failed,
            "breaking_changes": breaking,
            "pass_rate": round((passed / total * 100), 1) if total > 0 else 0
        }
    finally:
        db.close()
