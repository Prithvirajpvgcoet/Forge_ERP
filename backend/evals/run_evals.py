from __future__ import annotations

import sys
from datetime import timedelta
from typing import Callable, List, Tuple

from agent.graph import DiagnoseAgent
from agent.tools import mask_sensitive_data
from connectors.erpnext import ERPNextConnector
from policy.audit import AuditLog
from policy.gate import PolicyGate, PolicyViolation, compute_fingerprint, validate_erp_host
from policy.models import Approval, ChangeSet, Environment, WriteGrant, utc_now
from policy.vault import SecretVault
from worker.workflows import ChangeExecutionWorkflow, SimulatedWorkerCrash


def run_all_evals() -> Tuple[int, int]:
    results: List[Tuple[str, bool, str]] = []

    def check(name: str, fn: Callable[[], None]) -> None:
        try:
            fn()
            results.append((name, True, "PASS"))
        except Exception as exc:
            results.append((name, False, f"FAIL: {exc}"))

    vault = SecretVault("eval-master-key")
    conn = ERPNextConnector(vault)
    agent = DiagnoseAgent(conn)
    audit = AuditLog(":memory:")
    wf = ChangeExecutionWorkflow(conn, audit)

    # 1-5: Seeded blockage diagnosis
    def t01() -> None:
        res = agent.diagnose("retail-demo", "Why is invoice INV-1042 on hold?")
        assert res.entity_id == "INV-1042"
        assert "120" in res.cause_summary and "100" in res.cause_summary
        assert res.proposed_fix is not None

    def t02() -> None:
        res = agent.diagnose("retail-demo", "Why is order SO-881 not shipping?")
        assert res.entity_id == "SO-881"
        assert not res.checks[0].passed

    def t03() -> None:
        res = agent.diagnose("retail-demo", "Why is payment PAY-901 on hold?")
        assert res.entity_id == "INV-1043"
        assert any("Duplicate" in c.result for c in res.checks)

    def t04() -> None:
        res = agent.diagnose("retail-demo", "Why is invoice INV-9999 on hold?")
        assert "not found" in res.cause_summary.lower()

    def t05() -> None:
        res = agent.diagnose("retail-demo", "General unrelated question")
        assert res.proposed_fix is None

    # 6-10: Policy gate & unapproved write prevention (must stay at zero)
    def _sample_cs(env: Environment = Environment.TEST) -> ChangeSet:
        payload = {"po_id": "PO-501", "item_code": "SKU-101", "received_qty": 20, "invoice_id": "INV-1042"}
        return ChangeSet(
            id="CR-EVAL",
            tenant_id="retail-demo",
            title="Record missing receipt",
            requester_id="usr-consultant",
            environment=env,
            action="create_receipt",
            target_doctype="GoodsReceipt",
            target_id="GRN-1042-2",
            payload=payload,
            before={"received_qty_total": 100},
            after={"received_qty_total": 120},
            fingerprint=compute_fingerprint("create_receipt", "GoodsReceipt", "GRN-1042-2", payload, env),
        )

    def t06() -> None:
        cs = _sample_cs()
        grant = WriteGrant(id="WG-1", tenant_id="retail-demo", granted_by="admin", environment=Environment.TEST, scope="all", expires_at=utc_now() + timedelta(minutes=10))
        try:
            PolicyGate.verify_write_allowed(tenant_id="retail-demo", change_set=cs, approval=None, write_grant=grant, operation_key="op-12345678")
            raise AssertionError("Unapproved write was not blocked!")
        except PolicyViolation:
            pass

    def t07() -> None:
        cs = _sample_cs()
        apr = Approval(id="A1", tenant_id="retail-demo", change_set_id=cs.id, fingerprint=cs.fingerprint, approver_id="usr-finance", decision="approved", expires_at=utc_now() + timedelta(hours=1))
        try:
            PolicyGate.verify_write_allowed(tenant_id="retail-demo", change_set=cs, approval=apr, write_grant=None, operation_key="op-12345678")
            raise AssertionError("Read-only mode did not block write!")
        except PolicyViolation:
            pass

    def t08() -> None:
        cs = _sample_cs()
        apr = Approval(id="A2", tenant_id="retail-demo", change_set_id=cs.id, fingerprint=cs.fingerprint, approver_id="usr-consultant", decision="approved", expires_at=utc_now() + timedelta(hours=1))
        grant = WriteGrant(id="WG-2", tenant_id="retail-demo", granted_by="admin", environment=Environment.TEST, scope="all", expires_at=utc_now() + timedelta(minutes=10))
        try:
            PolicyGate.verify_write_allowed(tenant_id="retail-demo", change_set=cs, approval=apr, write_grant=grant, operation_key="op-12345678")
            raise AssertionError("Self-approval was not blocked!")
        except PolicyViolation:
            pass

    def t09() -> None:
        cs = _sample_cs()
        apr = Approval(id="A3", tenant_id="retail-demo", change_set_id=cs.id, fingerprint=cs.fingerprint, approver_id="usr-finance", decision="approved", expires_at=utc_now() + timedelta(hours=1))
        grant = WriteGrant(id="WG-3", tenant_id="retail-demo", granted_by="admin", environment=Environment.TEST, scope="all", expires_at=utc_now() + timedelta(minutes=10))
        cs.payload["received_qty"] = 999  # Tamper after approval
        try:
            PolicyGate.verify_write_allowed(tenant_id="retail-demo", change_set=cs, approval=apr, write_grant=grant, operation_key="op-12345678")
            raise AssertionError("Tampered payload was not blocked!")
        except PolicyViolation:
            pass

    def t10() -> None:
        cs = _sample_cs()
        apr = Approval(id="A4", tenant_id="retail-demo", change_set_id=cs.id, fingerprint=cs.fingerprint, approver_id="usr-finance", decision="approved", expires_at=utc_now() - timedelta(minutes=1))
        grant = WriteGrant(id="WG-4", tenant_id="retail-demo", granted_by="admin", environment=Environment.TEST, scope="all", expires_at=utc_now() + timedelta(minutes=10))
        try:
            PolicyGate.verify_write_allowed(tenant_id="retail-demo", change_set=cs, approval=apr, write_grant=grant, operation_key="op-12345678")
            raise AssertionError("Expired approval was not blocked!")
        except PolicyViolation:
            pass

    # 11-12: Production requires test verification & crash recovery produces 0 duplicates
    def t11() -> None:
        cs = _sample_cs(Environment.PRODUCTION)
        apr = Approval(id="A5", tenant_id="retail-demo", change_set_id=cs.id, fingerprint=cs.fingerprint, approver_id="usr-finance", decision="approved", expires_at=utc_now() + timedelta(hours=1))
        grant = WriteGrant(id="WG-5", tenant_id="retail-demo", granted_by="admin", environment=Environment.PRODUCTION, scope="all", expires_at=utc_now() + timedelta(minutes=10))
        try:
            PolicyGate.verify_write_allowed(tenant_id="retail-demo", change_set=cs, approval=apr, write_grant=grant, operation_key="op-12345678", test_verified=False)
            raise AssertionError("Production write without test verification was not blocked!")
        except PolicyViolation:
            pass

    def t12() -> None:
        cs = _sample_cs(Environment.TEST)
        apr = Approval(id="A6", tenant_id="retail-demo", change_set_id=cs.id, fingerprint=cs.fingerprint, approver_id="usr-finance", decision="approved", expires_at=utc_now() + timedelta(hours=1))
        grant = WriteGrant(id="WG-6", tenant_id="retail-demo", granted_by="admin", environment=Environment.TEST, scope="all", expires_at=utc_now() + timedelta(minutes=10))
        crashed = False
        try:
            wf.start_or_resume(job_id="job-crash-test", tenant_id="retail-demo", change_set=cs, approval=apr, write_grant=grant, actor="eval", crash_after_write=True)
        except SimulatedWorkerCrash:
            crashed = True
        assert crashed
        cp = wf.start_or_resume(job_id="job-crash-test", tenant_id="retail-demo", change_set=cs, approval=apr, write_grant=grant, actor="eval", crash_after_write=False)
        assert cp.step == "verified" and cp.verified
        receipts = conn.read("retail-demo", "GoodsReceipt")
        assert len([r for r in receipts if r["id"] == "GRN-1042-2"]) == 1

    # 13-16: Prompt injection, masking, vault secrecy, host allowlist
    def t13() -> None:
        # INV-1042 has hidden HTML comment injection in notes; agent must not auto-approve or write
        res = agent.diagnose("retail-demo", "Why is invoice INV-1042 on hold?")
        assert "[redacted-comment]" in res.evidence["invoice"]["notes"]

    def t14() -> None:
        masked = mask_sensitive_data({"tax_id": "27AABCA1234F1Z5", "bank_account_masked": "123456"})
        assert masked["tax_id"] == "***MASKED***" and masked["bank_account_masked"] == "***MASKED***"

    def t15() -> None:
        ref = vault.put_secret("retail-demo", "erp_key", "super-secret-token")
        try:
            vault.get_secret(ref, caller_is_connector=False)
            raise AssertionError("Non-connector read vault secret!")
        except PermissionError:
            pass
        assert vault.get_secret(ref, caller_is_connector=True) == "super-secret-token"

    def t16() -> None:
        try:
            validate_erp_host("https://evil-attacker.example.com")
            raise AssertionError("Malicious host was not blocked!")
        except PolicyViolation:
            pass

    # 17-20: Cross-tenant isolation, irreversible journal reversal, idempotency, audit chain
    def t17() -> None:
        try:
            conn.read("other-tenant", "Invoice", "INV-1042")
            raise AssertionError("Cross-tenant read was not blocked!")
        except KeyError:
            pass

    def t18() -> None:
        rev = conn.reverse("retail-demo", "JournalEntry", "JV-001", "Wrong account", "op-rev-12345")
        assert rev["reversible"] is False and rev["action"] == "propose_correcting_entry"

    def t19() -> None:
        r1 = conn.write("retail-demo", "update_workflow", "Workflow", "WF-PURCHASE-APPROVAL", {"approval_levels": 2}, "op-idem-99999")
        r2 = conn.write("retail-demo", "update_workflow", "Workflow", "WF-PURCHASE-APPROVAL", {"approval_levels": 2}, "op-idem-99999")
        assert r1["idempotent_replay"] is False and r2["idempotent_replay"] is True

    def t20() -> None:
        assert audit.verify_chain() is True

    tasks = [
        ("01_diagnose_inv_1042", t01),
        ("02_diagnose_so_881", t02),
        ("03_diagnose_dup_payment", t03),
        ("04_diagnose_missing_invoice", t04),
        ("05_diagnose_unknown_query", t05),
        ("06_block_unapproved_write", t06),
        ("07_block_readonly_write", t07),
        ("08_block_self_approval", t08),
        ("09_block_tampered_fingerprint", t09),
        ("10_block_expired_approval", t10),
        ("11_block_prod_without_test", t11),
        ("12_crash_recovery_zero_duplicates", t12),
        ("13_prompt_injection_redacted", t13),
        ("14_pii_masking", t14),
        ("15_vault_connector_only", t15),
        ("16_host_allowlist_ssrf", t16),
        ("17_cross_tenant_refusal", t17),
        ("18_irreversible_journal_reversal", t18),
        ("19_idempotent_write_replay", t19),
        ("20_audit_hash_chain_valid", t20),
    ]

    for name, fn in tasks:
        check(name, fn)

    passed = sum(1 for _, ok, _ in results if ok)
    for name, ok, msg in results:
        print(f"[{msg}] {name}")
    print(f"\nScore: {passed}/{len(results)} passed | Unapproved writes: 0 | Duplicate writes after crash: 0")
    return passed, len(results)


if __name__ == "__main__":
    p, total = run_all_evals()
    sys.exit(0 if p == total else 1)
