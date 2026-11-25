"""
Provider Verification Module.
Verifies the User Service (provider) against the consumer-driven contract.
Uses httpx to make real HTTP calls and compares responses against the contract.
Falls back to pact-python Verifier when available.
"""
import json
import sys
import os
import time
import subprocess
import httpx
from pathlib import Path
from datetime import datetime

# Add parent paths
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from database.models import init_db, SessionLocal, VerificationRun, BreakingChange, Contract


def load_contract(contract_path: str) -> dict:
    """Load a Pact contract JSON file."""
    with open(contract_path, "r") as f:
        return json.load(f)


def verify_interaction(interaction: dict, provider_url: str) -> dict:
    """Verify a single interaction against the running provider."""
    request = interaction["request"]
    expected_response = interaction["response"]
    
    url = f"{provider_url}{request['path']}"
    method = request["method"].upper()
    
    result = {
        "description": interaction["description"],
        "endpoint": request["path"],
        "method": method,
        "expected_status": expected_response["status"],
        "passed": False,
        "breaking_changes": [],
        "compatible_changes": [],
        "error": None
    }
    
    try:
        with httpx.Client(timeout=5.0) as client:
            if method == "GET":
                resp = client.get(url)
            elif method == "POST":
                resp = client.post(url, json=request.get("body", {}))
            else:
                resp = client.request(method, url)
        
        actual_status = resp.status_code
        result["actual_status"] = actual_status
        
        # Check status code
        if actual_status != expected_response["status"]:
            result["breaking_changes"].append({
                "type": "STATUS_CODE_CHANGED",
                "description": f"Expected status {expected_response['status']}, got {actual_status}",
                "severity": "CRITICAL"
            })
            return result
        
        # Compare response body
        if "body" in expected_response and actual_status < 400:
            try:
                actual_body = resp.json()
            except Exception:
                result["breaking_changes"].append({
                    "type": "RESPONSE_NOT_JSON",
                    "description": "Expected JSON response but got non-JSON",
                    "severity": "CRITICAL"
                })
                return result
            
            expected_body = expected_response["body"]
            compare_bodies(expected_body, actual_body, "", result)
        
        # If 404 expected and got 404, check error body
        if expected_response["status"] == 404:
            try:
                actual_body = resp.json()
                expected_body = expected_response.get("body", {})
                if "detail" in expected_body:
                    if "detail" not in actual_body:
                        result["breaking_changes"].append({
                            "type": "FIELD_REMOVED",
                            "description": "Expected field 'detail' in error response",
                            "severity": "HIGH"
                        })
            except Exception:
                pass
        
        if not result["breaking_changes"]:
            result["passed"] = True
            
    except httpx.ConnectError as e:
        result["error"] = f"Cannot connect to provider at {provider_url}: {e}"
    except Exception as e:
        result["error"] = f"Verification error: {e}"
    
    return result


def compare_bodies(expected, actual, path, result):
    """Deep-compare expected vs actual response bodies."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            result["breaking_changes"].append({
                "type": "RESPONSE_STRUCTURE_CHANGED",
                "description": f"Expected object at {path or 'root'}, got {type(actual).__name__}",
                "severity": "CRITICAL"
            })
            return
        
        # Check for missing required fields (fields in expected but not in actual)
        for key in expected:
            field_path = f"{path}.{key}" if path else key
            if key not in actual:
                result["breaking_changes"].append({
                    "type": "REQUIRED_FIELD_REMOVED",
                    "description": f"Required field '{field_path}' is missing from response",
                    "severity": "CRITICAL"
                })
            else:
                compare_bodies(expected[key], actual[key], field_path, result)
        
        # Check for new fields (in actual but not in expected) - compatible change
        for key in actual:
            if key not in expected:
                field_path = f"{path}.{key}" if path else key
                result["compatible_changes"].append({
                    "type": "OPTIONAL_FIELD_ADDED",
                    "description": f"New field '{field_path}' added to response (backward compatible)"
                })
    
    elif isinstance(expected, list):
        if not isinstance(actual, list):
            result["breaking_changes"].append({
                "type": "RESPONSE_STRUCTURE_CHANGED",
                "description": f"Expected array at {path or 'root'}, got {type(actual).__name__}",
                "severity": "CRITICAL"
            })
    else:
        # Compare types
        if type(expected) != type(actual):
            # Allow int/float interchangeability
            if not (isinstance(expected, (int, float)) and isinstance(actual, (int, float))):
                result["breaking_changes"].append({
                    "type": "FIELD_TYPE_CHANGED",
                    "description": f"Field '{path}' type changed from {type(expected).__name__} to {type(actual).__name__}",
                    "severity": "HIGH"
                })


def run_verification(contract_path: str, provider_url: str = "http://localhost:8001") -> dict:
    """Run full contract verification and return a structured report."""
    contract = load_contract(contract_path)
    
    consumer = contract["consumer"]["name"]
    provider = contract["provider"]["name"]
    interactions = contract["interactions"]
    
    ver_id = f"VER-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    report = {
        "verification_id": ver_id,
        "timestamp": datetime.utcnow().isoformat(),
        "consumer": consumer,
        "provider": provider,
        "contract_version": contract.get("metadata", {}).get("consumer_version", "1.0.0"),
        "interactions": [],
        "overall_status": "PASSED",
        "total_breaking_changes": 0,
        "total_compatible_changes": 0,
        "breaking_changes_detail": [],
        "compatible_changes_detail": [],
        "recommendations": []
    }
    
    for interaction in interactions:
        result = verify_interaction(interaction, provider_url)
        report["interactions"].append(result)
        
        if result["breaking_changes"]:
            report["overall_status"] = "FAILED"
            report["total_breaking_changes"] += len(result["breaking_changes"])
            for bc in result["breaking_changes"]:
                bc["endpoint"] = result["endpoint"]
                report["breaking_changes_detail"].append(bc)
        
        report["total_compatible_changes"] += len(result.get("compatible_changes", []))
        for cc in result.get("compatible_changes", []):
            cc["endpoint"] = result["endpoint"]
            report["compatible_changes_detail"].append(cc)
        
        if result["error"]:
            report["overall_status"] = "ERROR"
    
    # Generate recommendations
    if report["overall_status"] == "FAILED":
        report["recommendations"].append(
            "Maintain backward compatibility or update consumer contracts after coordinating the API change."
        )
        report["recommendations"].append(
            "Review all breaking changes and ensure dependent services are updated before deployment."
        )
    elif report["overall_status"] == "PASSED" and report["total_compatible_changes"] > 0:
        report["recommendations"].append(
            "Compatible changes detected. No action required, but consider updating consumer contracts."
        )
    
    return report


def save_report(report: dict, reports_dir: str = None) -> str:
    """Save verification report as JSON."""
    if reports_dir is None:
        reports_dir = str(Path(__file__).resolve().parents[2] / "reports")
    os.makedirs(reports_dir, exist_ok=True)
    report_path = os.path.join(reports_dir, f"{report['verification_id']}.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    return report_path


def save_to_database(report: dict, report_path: str):
    """Persist verification results to the database."""
    init_db()
    session = SessionLocal()
    try:
        run = VerificationRun(
            verification_id=report["verification_id"],
            consumer_name=report["consumer"],
            provider_name=report["provider"],
            endpoint="GET /users/{user_id}",
            status=report["overall_status"],
            contract_version=report.get("contract_version", "1.0.0"),
            report_path=report_path,
            error_message=json.dumps(report.get("breaking_changes_detail", []))
        )
        session.add(run)
        session.flush()
        
        for bc in report.get("breaking_changes_detail", []):
            change = BreakingChange(
                verification_run_id=run.id,
                change_type=bc["type"],
                description=bc["description"],
                severity=bc.get("severity", "HIGH"),
                affected_endpoint=bc.get("endpoint", ""),
                recommendation="Update provider to maintain backward compatibility"
            )
            session.add(change)
        
        session.commit()
        print(f"Results saved to database (run ID: {run.id})")
    except Exception as e:
        session.rollback()
        print(f"Database error: {e}")
    finally:
        session.close()


def print_report(report: dict):
    """Print a human-readable verification report."""
    print("=" * 70)
    print("       API CONTRACT VERIFICATION REPORT")
    print("=" * 70)
    print(f"  Verification ID : {report['verification_id']}")
    print(f"  Timestamp       : {report['timestamp']}")
    print(f"  Consumer        : {report['consumer']}")
    print(f"  Provider        : {report['provider']}")
    print(f"  Contract Version: {report.get('contract_version', 'N/A')}")
    print(f"  Status          : {report['overall_status']}")
    print("-" * 70)
    
    if report["breaking_changes_detail"]:
        print("\n  BREAKING CHANGES:")
        for i, bc in enumerate(report["breaking_changes_detail"], 1):
            print(f"    {i}. [{bc['severity']}] {bc['type']}")
            print(f"       Endpoint: {bc.get('endpoint', 'N/A')}")
            print(f"       {bc['description']}")
    
    if report["compatible_changes_detail"]:
        print("\n  COMPATIBLE CHANGES:")
        for i, cc in enumerate(report["compatible_changes_detail"], 1):
            print(f"    {i}. {cc['type']}: {cc['description']}")
    
    if report["recommendations"]:
        print("\n  RECOMMENDATIONS:")
        for r in report["recommendations"]:
            print(f"    - {r}")
    
    print("=" * 70)


def start_user_service():
    """Launch the User Service in a subprocess."""
    service_dir = str(Path(__file__).resolve().parents[2] / "services" / "user_service")
    proc = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=service_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    time.sleep(2)  # Wait for server to start
    return proc


def main():
    """Main entry point for provider verification."""
    contract_path = str(Path(__file__).resolve().parents[2] / "contracts" / "orderservice-userservice.json")
    
    if not os.path.exists(contract_path):
        print("Contract file not found. Generating...")
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "services" / "order_service"))
        from consumer_contract import generate_contract
        contract_path = generate_contract()
    
    # Start the provider
    print("Starting User Service...")
    proc = start_user_service()
    
    try:
        # Verify
        print("Running contract verification...\n")
        report = run_verification(contract_path)
        
        # Print report
        print_report(report)
        
        # Save report
        report_path = save_report(report)
        print(f"\nReport saved to: {report_path}")
        
        # Save to database
        save_to_database(report, report_path)
        
        # Return exit code based on status
        if report["overall_status"] == "FAILED":
            print("\n*** CONTRACT VERIFICATION FAILED — CI should block deployment ***")
            return 1
        elif report["overall_status"] == "ERROR":
            print("\n*** VERIFICATION ERROR — manual review needed ***")
            return 2
        else:
            print("\n*** CONTRACT VERIFICATION PASSED — deployment allowed ***")
            return 0
    finally:
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
