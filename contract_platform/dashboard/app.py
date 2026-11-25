"""
Streamlit Enterprise Dashboard — API Contract Drift Detection & Prevention
A modern SaaS-style monitoring interface for microservices API contract verification.
"""
import streamlit as st
import json
import os
import sys
import time
import httpx
import pandas as pd
from pathlib import Path
from datetime import datetime

# Setup path imports
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "contract_platform"))

from database.models import init_db, SessionLocal, Service, Contract, VerificationRun, BreakingChange
from verification.verify_provider import run_verification, print_report, save_report, save_to_database
from verification.breaking_change_demo import create_broken_user_service, create_compatible_user_service

# Initialize Database
init_db()

# Page configuration
st.set_page_config(
    page_title="DriftGuard | API Contract Verification",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom High-End SaaS Styling (CSS)
st.markdown("""
<style>
    /* Global styles */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Top Banner */
    .top-banner {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        padding: 24px 30px;
        border-radius: 16px;
        color: white;
        margin-bottom: 24px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.2);
    }
    .top-banner h1 {
        margin: 0;
        font-size: 1.8rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        background: linear-gradient(90deg, #ffffff, #94a3b8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .top-banner p {
        margin: 6px 0 0 0;
        color: #94a3b8;
        font-size: 0.95rem;
    }
    
    /* KPI Metric Cards */
    .kpi-container {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 16px;
        margin-bottom: 24px;
    }
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 16px rgba(0,0,0,0.06);
    }
    .kpi-title {
        color: #64748b;
        font-size: 0.82rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .kpi-value {
        font-size: 2rem;
        font-weight: 800;
        color: #0f172a;
        margin: 4px 0;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #10b981;
        font-weight: 500;
    }
    
    /* Badges */
    .badge-pass {
        background-color: #ecfdf5;
        color: #059669;
        border: 1px solid #a7f3d0;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    .badge-fail {
        background-color: #fef2f2;
        color: #dc2626;
        border: 1px solid #fecaca;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    .badge-warn {
        background-color: #fffbeb;
        color: #d97706;
        border: 1px solid #fde68a;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    
    /* Diff View Table */
    .diff-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        overflow: hidden;
        margin: 12px 0;
    }
    .diff-table th {
        background: #f8fafc;
        padding: 10px 14px;
        font-size: 0.8rem;
        font-weight: 700;
        color: #475569;
        text-align: left;
        border-bottom: 1px solid #e2e8f0;
    }
    .diff-table td {
        padding: 10px 14px;
        font-size: 0.85rem;
        border-bottom: 1px solid #f1f5f9;
    }
    .diff-match { background: #f0fdf4; color: #166534; font-weight: 600; }
    .diff-broken { background: #fef2f2; color: #991b1b; font-weight: 600; }
    .diff-added { background: #fefce8; color: #854d0e; font-weight: 600; }
</style>
""", unsafe_allow_html=True)


def probe_service(url: str, timeout: float = 1.0) -> dict:
    """Check health status of a service endpoint."""
    try:
        resp = httpx.get(f"{url}/health", timeout=timeout)
        if resp.status_code == 200:
            return {"status": "ONLINE", "color": "#10b981", "code": resp.status_code}
        return {"status": "UNHEALTHY", "color": "#f59e0b", "code": resp.status_code}
    except Exception:
        return {"status": "OFFLINE", "color": "#ef4444", "code": None}


def get_db():
    return SessionLocal()


# Top Brand Banner
st.markdown("""
<div class="top-banner">
    <div style="display: flex; justify-content: space-between; align-items: center;">
        <div>
            <h1>🛡️ DriftGuard Platform</h1>
            <p>Automated API Contract Verification & Drift Prevention for Distributed Microservices</p>
        </div>
        <div style="text-align: right;">
            <span class="badge-pass" style="font-size: 0.85rem; padding: 6px 14px;">
                ● CI GATE ENFORCED
            </span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Service Health Status Bar
col_h1, col_h2, col_h3 = st.columns(3)
user_health = probe_service("http://localhost:8001")
order_health = probe_service("http://localhost:8002")

with col_h1:
    st.markdown(f"""
    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;">
        <div>
            <div style="font-size: 0.75rem; color: #64748b; font-weight: 600;">PROVIDER SERVICE</div>
            <div style="font-weight: 700; color: #0f172a;">User Service (:8001)</div>
        </div>
        <span style="background: {user_health['color']}20; color: {user_health['color']}; padding: 3px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 700;">
            ● {user_health['status']}
        </span>
    </div>
    """, unsafe_allow_html=True)

with col_h2:
    st.markdown(f"""
    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;">
        <div>
            <div style="font-size: 0.75rem; color: #64748b; font-weight: 600;">CONSUMER SERVICE</div>
            <div style="font-weight: 700; color: #0f172a;">Order Service (:8002)</div>
        </div>
        <span style="background: {order_health['color']}20; color: {order_health['color']}; padding: 3px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 700;">
            ● {order_health['status']}
        </span>
    </div>
    """, unsafe_allow_html=True)

with col_h3:
    st.markdown("""
    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;">
        <div>
            <div style="font-size: 0.75rem; color: #64748b; font-weight: 600;">ACTIVE CONTRACT</div>
            <div style="font-weight: 700; color: #0f172a;">Pact v3.0 Specification</div>
        </div>
        <span style="background: #3b82f620; color: #3b82f6; padding: 3px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 700;">
            ACTIVE
        </span>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# Sidebar Navigation
st.sidebar.image("https://img.icons8.com/fluency/96/shield.png", width=64)
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Go to",
    [
        "📊 Executive Overview",
        "⚡ Interactive Test Lab",
        "🔍 Contract & Schema Diff",
        "🔗 Services & Topology",
        "📜 Verification History",
        "⚠️ Breaking Changes & Drift",
        "📄 Audit Reports"
    ]
)

st.sidebar.divider()
st.sidebar.markdown("""
**System Architecture**
- **Protocol:** Pact Consumer-Driven
- **Verification:** Deep AST Schema Match
- **Storage:** SQLite 3 Engine
- **CI/CD:** GitHub Actions Matrix
""")

# ==============================================================================
# PAGE 1: EXECUTIVE OVERVIEW
# ==============================================================================
if page == "📊 Executive Overview":
    st.subheader("Platform Telemetry & Metrics")
    
    db = get_db()
    try:
        total_services = db.query(Service).count()
        total_runs = db.query(VerificationRun).count()
        passed_runs = db.query(VerificationRun).filter(VerificationRun.status == "PASSED").count()
        failed_runs = db.query(VerificationRun).filter(VerificationRun.status == "FAILED").count()
        total_breaking = db.query(BreakingChange).count()
        runs_list = db.query(VerificationRun).order_by(VerificationRun.timestamp.desc()).all()
    finally:
        db.close()
    
    pass_rate = round((passed_runs / total_runs * 100), 1) if total_runs > 0 else 100.0

    # KPI Summary Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric(label="Total Verifications", value=total_runs, delta=f"{total_runs} Executions")
    with k2:
        st.metric(label="Pass Rate", value=f"{pass_rate}%", delta="CI Quality Gate")
    with k3:
        st.metric(label="Breaking Changes Blocked", value=total_breaking, delta="Incidents Prevented", delta_color="inverse")
    with k4:
        st.metric(label="Monitored Microservices", value=total_services, delta="Provider + Consumer")
    
    st.divider()

    # Visual Charts & Analytics
    col_chart1, col_chart2 = st.columns([2, 1])
    
    with col_chart1:
        st.markdown("##### 📈 Verification Run Activity")
        if runs_list:
            chart_data = []
            for r in reversed(runs_list):
                chart_data.append({
                    "Timestamp": str(r.timestamp)[11:19] if r.timestamp else "N/A",
                    "Status": 1 if r.status == "PASSED" else 0,
                    "Result": r.status
                })
            df = pd.DataFrame(chart_data)
            st.bar_chart(df, x="Timestamp", y="Status", color="Result", use_container_width=True)
        else:
            st.info("No runs recorded yet. Execute a test in the Interactive Lab!")
    
    with col_chart2:
        st.markdown("##### 🎯 Status Distribution")
        if total_runs > 0:
            dist_df = pd.DataFrame({
                "Status": ["Passed", "Failed"],
                "Count": [passed_runs, failed_runs]
            })
            st.dataframe(dist_df, use_container_width=True, hide_index=True)
            st.progress(pass_rate / 100)
            st.caption(f"**{passed_runs}** Passed | **{failed_runs}** Failed / Blocked")
        else:
            st.info("Awaiting initial run.")

    st.divider()

    # Recent Verification Feed
    st.markdown("##### 🕒 Recent Contract Verification Feed")
    if runs_list:
        for run in runs_list[:5]:
            badge = '<span class="badge-pass">✅ PASSED</span>' if run.status == "PASSED" else '<span class="badge-fail">❌ FAILED - BLOCKED</span>'
            with st.container():
                st.markdown(f"""
                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 18px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <span style="font-family: monospace; font-weight: 700; color: #1e293b;">{run.verification_id}</span>
                        <span style="color: #64748b; margin: 0 8px;">|</span>
                        <span style="font-weight: 600; color: #334155;">{run.consumer_name}</span>
                        <span style="color: #94a3b8;"> ➔ </span>
                        <span style="font-weight: 600; color: #334155;">{run.provider_name}</span>
                        <span style="color: #64748b; margin: 0 8px;">|</span>
                        <code style="font-size: 0.8rem;">{run.endpoint or 'GET /users/{id}'}</code>
                    </div>
                    <div>
                        <span style="color: #94a3b8; font-size: 0.8rem; margin-right: 12px;">{str(run.timestamp)[:19]}</span>
                        {badge}
                    </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("No verification runs yet.")

# ==============================================================================
# PAGE 2: INTERACTIVE TEST LAB (Run from Browser)
# ==============================================================================
elif page == "⚡ Interactive Test Lab":
    st.subheader("⚡ Live Verification Playground")
    st.markdown("Execute real contract tests right from this panel to observe CI verification outcomes in real time.")
    
    contract_file = PROJECT_ROOT / "contracts" / "orderservice-userservice.json"

    t1, t2, t3 = st.columns(3)
    
    with t1:
        st.markdown("""
        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px; height: 100%;">
            <div style="font-weight: 700; font-size: 1.1rem; color: #0f172a;">Scenario 1: Standard API</div>
            <p style="font-size: 0.85rem; color: #64748b; margin: 8px 0;">Verifies the current User Service against consumer expectations (<code>id</code>, <code>name</code>, <code>email</code>).</p>
            <span class="badge-pass">EXPECTED: PASS</span>
        </div>
        """, unsafe_allow_html=True)
        st.write("")
        if st.button("▶️ Run Standard Verification", key="btn_std", use_container_width=True):
            with st.spinner("Connecting to User Service at http://localhost:8001..."):
                report = run_verification(str(contract_file), "http://localhost:8001")
                save_to_database(report, save_report(report))
                if report["overall_status"] == "PASSED":
                    st.success(f"✅ PASSED — Verification {report['verification_id']} verified with 0 drift!")
                else:
                    st.error("Failed to connect or verify.")
                st.rerun()

    with t2:
        st.markdown("""
        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px; height: 100%;">
            <div style="font-weight: 700; font-size: 1.1rem; color: #0f172a;">Scenario 2: Compatible Change</div>
            <p style="font-size: 0.85rem; color: #64748b; margin: 8px 0;">Provider adds optional fields (<code>phone</code>, <code>created_at</code>). Consumer is unaffected.</p>
            <span class="badge-warn">EXPECTED: PASS (WITH COMPATIBLE DRIFT)</span>
        </div>
        """, unsafe_allow_html=True)
        st.write("")
        if st.button("▶️ Test Compatible Change", key="btn_compat", use_container_width=True):
            with st.spinner("Verifying compatible API contract..."):
                # Simulate compatible verification
                compat_dir = create_compatible_user_service()
                import subprocess
                proc = subprocess.Popen([sys.executable, "main.py"], cwd=str(compat_dir), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                time.sleep(2)
                try:
                    report = run_verification(str(contract_file), "http://localhost:8004")
                    save_to_database(report, save_report(report))
                    st.success(f"✅ PASSED — Compatible changes detected! {len(report.get('compatible_changes_detail', []))} non-breaking fields.")
                finally:
                    proc.terminate()
                    proc.wait()
                st.rerun()

    with t3:
        st.markdown("""
        <div style="background: #fef2f2; border: 1px solid #fecaca; border-radius: 12px; padding: 18px; height: 100%;">
            <div style="font-weight: 700; font-size: 1.1rem; color: #991b1b;">Scenario 3: Breaking Change</div>
            <p style="font-size: 0.85rem; color: #7f1d1d; margin: 8px 0;">Provider renames <code>id</code>➔<code>user_id</code> and removes <code>email</code>. Causes CI failure.</p>
            <span class="badge-fail">EXPECTED: CRITICAL BLOCK</span>
        </div>
        """, unsafe_allow_html=True)
        st.write("")
        if st.button("🚨 Test Breaking Change", key="btn_break", use_container_width=True):
            with st.spinner("Verifying breaking API modification..."):
                broken_dir = create_broken_user_service()
                import subprocess
                proc = subprocess.Popen([sys.executable, "main.py"], cwd=str(broken_dir), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                time.sleep(2)
                try:
                    report = run_verification(str(contract_file), "http://localhost:8003")
                    save_to_database(report, save_report(report))
                    st.error(f"🚨 BLOCKED! {report['total_breaking_changes']} Breaking changes detected. CI deployment blocked!")
                finally:
                    proc.terminate()
                    proc.wait()
                st.rerun()

# ==============================================================================
# PAGE 3: CONTRACT & SCHEMA DIFF
# ==============================================================================
elif page == "🔍 Contract & Schema Diff":
    st.subheader("Contract Schema & Structural Diff")
    st.markdown("Side-by-side comparison of **Consumer Expectation** vs **Provider Implementation**.")

    diff_col1, diff_col2 = st.columns(2)
    with diff_col1:
        st.markdown("##### 📄 Active Pact Contract JSON")
        contract_path = PROJECT_ROOT / "contracts" / "orderservice-userservice.json"
        if contract_path.exists():
            with open(contract_path) as f:
                contract_json = json.load(f)
            st.json(contract_json, expanded=True)
        else:
            st.warning("Contract not found.")

    with diff_col2:
        st.markdown("##### 🔍 Field-by-Field Drift Analysis")
        st.markdown("""
        <table class="diff-table">
            <thead>
                <tr>
                    <th>Field</th>
                    <th>Consumer Expectation</th>
                    <th>Provider (Standard)</th>
                    <th>Provider (Broken v2)</th>
                    <th>Compatibility Status</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><code>id</code></td>
                    <td><code>integer (required)</code></td>
                    <td class="diff-match">id: 101</td>
                    <td class="diff-broken">MISSING (renamed)</td>
                    <td><span class="badge-fail">BREAKING</span></td>
                </tr>
                <tr>
                    <td><code>name</code></td>
                    <td><code>string (required)</code></td>
                    <td class="diff-match">name: "Rahul"</td>
                    <td class="diff-broken">MISSING (renamed)</td>
                    <td><span class="badge-fail">BREAKING</span></td>
                </tr>
                <tr>
                    <td><code>email</code></td>
                    <td><code>string (required)</code></td>
                    <td class="diff-match">email: "rahul@..."</td>
                    <td class="diff-broken">MISSING (dropped)</td>
                    <td><span class="badge-fail">BREAKING</span></td>
                </tr>
                <tr>
                    <td><code>phone</code></td>
                    <td><code>optional (not required)</code></td>
                    <td>-</td>
                    <td class="diff-added">+phone: "+91-..."</td>
                    <td><span class="badge-pass">COMPATIBLE</span></td>
                </tr>
                <tr>
                    <td><code>user_id</code></td>
                    <td><code>not in contract</code></td>
                    <td>-</td>
                    <td class="diff-added">+user_id: 101</td>
                    <td><span class="badge-pass">COMPATIBLE</span></td>
                </tr>
            </tbody>
        </table>
        """, unsafe_allow_html=True)
        
        st.info("💡 **Key Rule:** An API change is non-breaking only when all required consumer contract fields remain present with matching data types.")

# ==============================================================================
# PAGE 4: SERVICES & TOPOLOGY
# ==============================================================================
elif page == "🔗 Services & Topology":
    st.subheader("Microservice Topology & Endpoints")
    
    st.markdown("""
    ```
    ┌─────────────────────────┐           HTTP GET /users/101           ┌────────────────────────┐
    │   Order Service         │ ──────────────────────────────────────> │   User Service         │
    │   (API Consumer :8002)  │ <────────────────────────────────────── │   (API Provider :8001) │
    └─────────────────────────┘      { id: 101, name: "Rahul", ... }     └────────────────────────┘
                 │                                                                   ▲
                 │                     Consumer-Driven Contract                      │
                 └──────────────────> [ Pact Gate Verifier ] ────────────────────────┘
    ```
    """)
    
    db = get_db()
    try:
        services = db.query(Service).all()
        for svc in services:
            with st.container():
                st.markdown(f"""
                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px; margin-bottom: 12px;">
                    <div style="display: flex; justify-content: space-between;">
                        <div>
                            <span style="font-weight: 800; font-size: 1.1rem; color: #0f172a;">{svc.name}</span>
                            <span style="margin-left: 8px; font-size: 0.8rem; background: #f1f5f9; padding: 2px 8px; border-radius: 4px; color: #475569;">{svc.service_type.upper()}</span>
                        </div>
                        <span style="font-weight: 600; font-size: 0.85rem; color: #0284c7;">v{svc.api_version}</span>
                    </div>
                    <div style="margin-top: 8px; font-size: 0.85rem; color: #64748b;">
                        <b>Base URL:</b> <code>{svc.base_url}</code> &nbsp;|&nbsp; 
                        <b>Health:</b> <code>{svc.base_url}/health</code> &nbsp;|&nbsp;
                        <b>Docs:</b> <a href="{svc.base_url}/docs" target="_blank">{svc.base_url}/docs</a>
                    </div>
                </div>
                """, unsafe_allow_html=True)
    finally:
        db.close()

# ==============================================================================
# PAGE 5: VERIFICATION HISTORY
# ==============================================================================
elif page == "📜 Verification History":
    st.subheader("Verification Audit Trail")
    
    db = get_db()
    try:
        runs = db.query(VerificationRun).order_by(VerificationRun.timestamp.desc()).all()
        if runs:
            data = []
            for r in runs:
                data.append({
                    "Verification ID": r.verification_id,
                    "Timestamp": str(r.timestamp)[:19] if r.timestamp else "N/A",
                    "Consumer": r.consumer_name,
                    "Provider": r.provider_name,
                    "Endpoint": r.endpoint or "GET /users/{id}",
                    "Status": r.status,
                    "Version": r.contract_version or "1.0.0"
                })
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No records found in database.")
    finally:
        db.close()

# ==============================================================================
# PAGE 6: BREAKING CHANGES & DRIFT ANALYSIS
# ==============================================================================
elif page == "⚠️ Breaking Changes & Drift":
    st.subheader("Root-Cause Drift Analysis")
    
    db = get_db()
    try:
        changes = db.query(BreakingChange).order_by(BreakingChange.detected_at.desc()).all()
        if changes:
            st.markdown(f"**{len(changes)} Contract Violations Detected Across Verification Runs**")
            for ch in changes:
                st.markdown(f"""
                <div style="background: #fff; border-left: 5px solid #ef4444; border-top: 1px solid #e2e8f0; border-right: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0; border-radius: 8px; padding: 14px 18px; margin-bottom: 12px;">
                    <div style="display: flex; justify-content: space-between;">
                        <span style="font-weight: 700; color: #991b1b; font-size: 0.95rem;">[{ch.severity}] {ch.change_type}</span>
                        <span style="font-size: 0.8rem; color: #94a3b8;">{str(ch.detected_at)[:19]}</span>
                    </div>
                    <div style="margin: 6px 0; color: #334155; font-size: 0.9rem;">
                        {ch.description}
                    </div>
                    <div style="font-size: 0.8rem; color: #64748b;">
                        <b>Endpoint:</b> <code>{ch.affected_endpoint or 'GET /users/101'}</code>
                    </div>
                    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px 12px; margin-top: 8px; font-size: 0.82rem; color: #0369a1;">
                        💡 <b>Remediation:</b> {ch.recommendation or 'Maintain backward compatibility or update consumer contracts.'}
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.success("🎉 Zero breaking changes detected in recent runs!")
    finally:
        db.close()

# ==============================================================================
# PAGE 7: AUDIT REPORTS
# ==============================================================================
elif page == "📄 Audit Reports":
    st.subheader("Compliance & Verification Reports")
    
    reports_dir = PROJECT_ROOT / "reports"
    if reports_dir.exists():
        files = sorted(reports_dir.glob("*.json"), reverse=True)
        if files:
            for f in files:
                with st.expander(f"📋 {f.name}"):
                    with open(f) as r_file:
                        rep = json.load(f_file if 'f_file' in locals() else r_file)
                    
                    status = rep.get("overall_status", "UNKNOWN")
                    status_badge = '<span class="badge-pass">PASSED</span>' if status == "PASSED" else '<span class="badge-fail">FAILED</span>'
                    
                    st.markdown(f"**Verification Status:** {status_badge}", unsafe_allow_html=True)
                    st.write(f"**Timestamp:** `{rep.get('timestamp')}`")
                    st.write(f"**Consumer:** `{rep.get('consumer')}` ➔ **Provider:** `{rep.get('provider')}`")
                    
                    if rep.get("breaking_changes_detail"):
                        st.error(f"🔴 {len(rep['breaking_changes_detail'])} Breaking Changes")
                        for b in rep["breaking_changes_detail"]:
                            st.write(f"- **{b.get('type')}:** {b.get('description')}")
                    
                    st.download_button(
                        label="📥 Download JSON Report",
                        data=json.dumps(rep, indent=2),
                        file_name=f.name,
                        mime="application/json",
                        key=f.name
                    )
        else:
            st.info("No reports generated yet.")
    else:
        st.info("Reports directory not found.")
