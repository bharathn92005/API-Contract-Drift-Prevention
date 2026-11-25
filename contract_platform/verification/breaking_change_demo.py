"""
Demo script: Introduces a breaking change in User Service and verifies.
This demonstrates the core value proposition of the platform.
"""
import json
import sys
import os
import time
import subprocess
import shutil
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.verify_provider import run_verification, print_report, save_report, save_to_database

PROJECT_ROOT = Path(__file__).resolve().parents[2]
USER_SERVICE_DIR = PROJECT_ROOT / "services" / "user_service"
CONTRACTS_DIR = PROJECT_ROOT / "contracts"


def create_broken_user_service():
    """Create a modified User Service with breaking changes."""
    broken_code = '''import os, logging, uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="User Service (BROKEN)", version="2.0.0")

class User(BaseModel):
    user_id: int       # BREAKING: renamed from 'id'
    full_name: str     # BREAKING: renamed from 'name'
    # BREAKING: 'email' field removed entirely

USERS_DB = {
    101: User(user_id=101, full_name="Rahul"),
    102: User(user_id=102, full_name="Alice"),
}

@app.get("/health")
def health():
    return {"status": "ok", "service": "user-service", "version": "2.0.0"}

@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int):
    user = USERS_DB.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return user

if __name__ == "__main__":
    port = int(os.getenv("USER_SERVICE_PORT", "8003"))
    uvicorn.run(app, host="0.0.0.0", port=port)
'''
    broken_dir = PROJECT_ROOT / "services" / "user_service_broken"
    broken_dir.mkdir(parents=True, exist_ok=True)
    
    with open(broken_dir / "main.py", "w") as f:
        f.write(broken_code)
    
    return broken_dir


def create_compatible_user_service():
    """Create a modified User Service with only compatible changes."""
    compatible_code = '''import os, logging, uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="User Service (Compatible)", version="1.1.0")

class User(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str] = None    # COMPATIBLE: new optional field
    created_at: Optional[str] = None  # COMPATIBLE: new optional field

USERS_DB = {
    101: User(id=101, name="Rahul", email="rahul@example.com", phone="+91-9876543210"),
    102: User(id=102, name="Alice", email="alice@example.com"),
}

@app.get("/health")
def health():
    return {"status": "ok", "service": "user-service", "version": "1.1.0"}

@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int):
    user = USERS_DB.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return user

if __name__ == "__main__":
    port = int(os.getenv("USER_SERVICE_PORT", "8004"))
    uvicorn.run(app, host="0.0.0.0", port=port)
'''
    compat_dir = PROJECT_ROOT / "services" / "user_service_compatible"
    compat_dir.mkdir(parents=True, exist_ok=True)
    
    with open(compat_dir / "main.py", "w") as f:
        f.write(compatible_code)
    
    return compat_dir


def run_demo():
    """Run the full demonstration."""
    print("=" * 70)
    print("  API CONTRACT DRIFT DETECTION - FULL DEMONSTRATION")
    print("=" * 70)
    
    contract_path = str(CONTRACTS_DIR / "orderservice-userservice.json")
    if not os.path.exists(contract_path):
        sys.path.insert(0, str(PROJECT_ROOT / "services" / "order_service"))
        from consumer_contract import generate_contract
        contract_path = generate_contract()
    
    # ---- TEST 1: Normal API (should PASS) ----
    print("\n" + "=" * 70)
    print("  TEST 1: Normal User Service (expected: PASS)")
    print("=" * 70)
    
    proc1 = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=str(USER_SERVICE_DIR),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    time.sleep(2)
    
    try:
        report1 = run_verification(contract_path, "http://localhost:8001")
        print_report(report1)
        save_report(report1)
        save_to_database(report1, save_report(report1))
    finally:
        proc1.terminate()
        proc1.wait()
    
    # ---- TEST 2: Compatible Change (should PASS) ----
    print("\n" + "=" * 70)
    print("  TEST 2: Compatible Change — Optional fields added (expected: PASS)")
    print("=" * 70)
    
    compat_dir = create_compatible_user_service()
    proc2 = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=str(compat_dir),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    time.sleep(2)
    
    try:
        report2 = run_verification(contract_path, "http://localhost:8004")
        print_report(report2)
        save_report(report2)
        save_to_database(report2, save_report(report2))
    finally:
        proc2.terminate()
        proc2.wait()
    
    # ---- TEST 3: Breaking Change (should FAIL) ----
    print("\n" + "=" * 70)
    print("  TEST 3: Breaking Change — Fields renamed/removed (expected: FAIL)")
    print("=" * 70)
    
    broken_dir = create_broken_user_service()
    proc3 = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=str(broken_dir),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    time.sleep(2)
    
    try:
        report3 = run_verification(contract_path, "http://localhost:8003")
        print_report(report3)
        save_report(report3)
        save_to_database(report3, save_report(report3))
    finally:
        proc3.terminate()
        proc3.wait()
    
    # ---- Summary ----
    print("\n" + "=" * 70)
    print("  DEMONSTRATION SUMMARY")
    print("=" * 70)
    print(f"  Test 1 (Normal API)        : {report1['overall_status']}")
    print(f"  Test 2 (Compatible Change) : {report2['overall_status']}")
    print(f"  Test 3 (Breaking Change)   : {report3['overall_status']}")
    print("=" * 70)
    
    # Verify correctness
    assert report1["overall_status"] == "PASSED", "Test 1 should PASS"
    assert report2["overall_status"] == "PASSED", "Test 2 should PASS"  
    assert report3["overall_status"] == "FAILED", "Test 3 should FAIL"
    print("\n  All demo assertions passed!")


if __name__ == "__main__":
    run_demo()
