from __future__ import annotations

import os
from datetime import timedelta
from typing import Dict, List

from agent.graph import DiagnoseAgent
from connectors.erpnext import ERPNextConnector
from policy.audit import AuditLog
from policy.gate import compute_fingerprint
from policy.models import (
    Approval,
    ChangeSet,
    Environment,
    Requirement,
    TestRun,
    WriteGrant,
    utc_now,
)
from policy.vault import SecretVault
from worker.workflows import ChangeExecutionWorkflow


class ForgeStore:
    """In-process application store wiring Vault, AuditLog, Connector, Agent, and Workflow."""

    def __init__(self, db_path: str | None = None) -> None:
        resolved_db = db_path or os.getenv("FORGE_DB_PATH", "./data/forge_erp.db")
        self.vault = SecretVault()
        self.audit = AuditLog(resolved_db)
        self.connector = ERPNextConnector(self.vault)
        self.agent = DiagnoseAgent(self.connector)
        self.workflow = ChangeExecutionWorkflow(self.connector, self.audit)

        self.workspace_configs: Dict[str, dict] = {
            "retail-demo": {
                "streams": ["retail"],
                "erp": "ERPNext",
                "test_site_url": "https://test.yourcompany.com",
                "vault_ref": None,
                "mode": "Read-only",
            }
        }
        self.write_grants: Dict[str, List[WriteGrant]] = {}
        self.change_sets: Dict[str, ChangeSet] = {}
        self.approvals: Dict[str, Approval] = {}
        self.requirements: Dict[str, List[Requirement]] = {}
        self.test_runs: Dict[str, List[TestRun]] = {}

        self._seed_demo_data()

    def _seed_demo_data(self) -> None:
        tid = "retail-demo"
        cr17_payload = {
            "approval_levels": 2,
            "second_approver": "Finance head",
            "threshold": "₹5,00,000",
        }
        cr17_fp = compute_fingerprint(
            "update_workflow",
            "Workflow",
            "WF-PURCHASE-APPROVAL",
            cr17_payload,
            Environment.TEST,
        )
        self.change_sets["CR-17"] = ChangeSet(
            id="CR-17",
            tenant_id=tid,
            title="CR-17: Approval step for purchases above ₹5 lakh",
            requester_id="usr-consultant",
            environment=Environment.TEST,
            action="update_workflow",
            target_doctype="Workflow",
            target_id="WF-PURCHASE-APPROVAL",
            payload=cr17_payload,
            before={
                "approval_levels": 1,
                "second_approver": "None",
                "threshold": "None",
            },
            after=cr17_payload,
            fingerprint=cr17_fp,
            status="Waiting for approval",
            requirement_id="R-02",
            test_summary="Test site: 6 of 6 tests passed. Approval covers this exact change and expires in 24 hours.",
        )

        self.requirements[tid] = [
            Requirement(
                id="R-01",
                tenant_id=tid,
                text="Match invoice to order and receipt",
                source="Workshop 1, finance",
                status="Signed off",
            ),
            Requirement(
                id="R-02",
                tenant_id=tid,
                text="Block sales above credit limit",
                source="Policy document, p. 4",
                status="Signed off",
            ),
            Requirement(
                id="R-03",
                tenant_id=tid,
                text="Allow returns within 30 days",
                source="Store manager interview",
                status="Conflicts R-04",
                conflicts_with="R-04",
            ),
            Requirement(
                id="R-04",
                tenant_id=tid,
                text="Allow returns within 15 days",
                source="Returns policy",
                status="Conflicts R-03",
                conflicts_with="R-03",
            ),
        ]

        self.test_runs[tid] = [
            TestRun(id="TR-1", tenant_id=tid, case_name="Three-way match", result="Pass", requirement_id="R-01"),
            TestRun(id="TR-2", tenant_id=tid, case_name="Credit limit block", result="Pass", requirement_id="R-02"),
            TestRun(id="TR-3", tenant_id=tid, case_name="Kill and resume write", result="No duplicates", requirement_id="R-01"),
            TestRun(id="TR-4", tenant_id=tid, case_name="Return after 30 days", result="Fail", requirement_id="R-03"),
        ]

        if not self.audit.list_entries(tid, limit=5):
            self.audit.append(
                tenant_id=tid,
                actor="agent",
                event_type="WORKFLOW_READ",
                detail="Agent read the workflow",
                change_set_id="CR-17",
            )
            self.audit.append(
                tenant_id=tid,
                actor="agent",
                event_type="DRY_RUN_PREPARED",
                detail="Dry run prepared",
                change_set_id="CR-17",
            )

    def get_active_write_grant(self, tenant_id: str, environment: Environment) -> WriteGrant | None:
        now = utc_now()
        grants = self.write_grants.get(tenant_id, [])
        for g in reversed(grants):
            if not g.revoked and g.environment == environment and g.expires_at > now:
                return g
        return None
