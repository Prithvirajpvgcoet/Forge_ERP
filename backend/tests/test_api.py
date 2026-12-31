from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def _login(email: str) -> str:
    resp = client.post("/auth/login", json={"email": email, "password": "demo-password"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_health_and_audit_chain() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["audit_chain_valid"] is True


def test_diagnose_and_approval_flow_enforces_separate_approver() -> None:
    consultant_tok = _login("consultant@retail.example")
    approver_tok = _login("approver@retail.example")

    # 1. Diagnose INV-1042
    diag = client.post(
        "/diagnose",
        json={"query": "Why is invoice INV-1042 on hold?"},
        headers={"Authorization": f"Bearer {consultant_tok}"},
    )
    assert diag.status_code == 200
    body = diag.json()
    assert body["entity_id"] == "INV-1042"
    assert body["proposed_fix"]["action"] == "create_receipt"

    # 2. Prepare dry-run change set
    dry = client.post(
        "/changes/dry-run",
        json={
            "title": "Record 20 units receipt for INV-1042",
            "action": body["proposed_fix"]["action"],
            "target_doctype": body["proposed_fix"]["target_doctype"],
            "target_id": body["proposed_fix"]["target_id"],
            "payload": body["proposed_fix"]["payload"],
            "environment": "test",
        },
        headers={"Authorization": f"Bearer {consultant_tok}"},
    )
    assert dry.status_code == 200
    cs_id = dry.json()["id"]

    # 3. Consultant cannot self-approve
    self_apr = client.post(
        f"/changes/{cs_id}/approve",
        headers={"Authorization": f"Bearer {consultant_tok}"},
    )
    assert self_apr.status_code == 403

    # 4. Separate approver approves, grants write access, and executes
    apr = client.post(
        f"/changes/{cs_id}/approve",
        headers={"Authorization": f"Bearer {approver_tok}"},
    )
    assert apr.status_code == 200

    grant = client.post(
        "/write-grants",
        json={"environment": "test", "scope": "test-site-fixes", "duration_minutes": 15},
        headers={"Authorization": f"Bearer {approver_tok}"},
    )
    assert grant.status_code == 200

    exe = client.post(
        f"/changes/{cs_id}/execute",
        headers={"Authorization": f"Bearer {consultant_tok}"},
    )
    assert exe.status_code == 200
    assert exe.json()["verified"] is True


def test_cross_tenant_change_is_refused() -> None:
    other_tok = _login("other@manufacturing.example")
    resp = client.post(
        "/changes/CR-17/approve",
        headers={"Authorization": f"Bearer {other_tok}"},
    )
    assert resp.status_code == 404
