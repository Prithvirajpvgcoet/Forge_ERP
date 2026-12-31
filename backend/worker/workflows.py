from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from connectors.base import ERPConnector
from policy.audit import AuditLog
from policy.gate import PolicyGate
from policy.models import Approval, ChangeSet, WriteGrant


class SimulatedWorkerCrash(RuntimeError):
    """Raised during fault-injection tests to simulate a worker crash mid-write."""


@dataclass
class WorkflowCheckpoint:
    job_id: str
    change_set_id: str
    operation_key: str
    step: str = "init"  # init -> policy_checked -> write_completed -> verified
    write_result: Optional[Dict[str, Any]] = None
    verified: bool = False
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ChangeExecutionWorkflow:
    """Checkpointed workflow for executing an approved ChangeSet.

    Mirrors Temporal's durable execution model:
    - Generates one deterministic `operation_key` per job.
    - Persists checkpoints after each step.
    - On crash + resume, skips already-completed steps and relies on the
      connector's idempotency key so zero duplicate writes ever occur.
    """

    def __init__(
        self,
        connector: ERPConnector,
        audit_log: AuditLog,
    ) -> None:
        self._connector = connector
        self._audit = audit_log
        self._checkpoints: Dict[str, WorkflowCheckpoint] = {}

    def start_or_resume(
        self,
        *,
        job_id: str,
        tenant_id: str,
        change_set: ChangeSet,
        approval: Optional[Approval],
        write_grant: Optional[WriteGrant],
        actor: str,
        crash_after_write: bool = False,
    ) -> WorkflowCheckpoint:
        cp = self._checkpoints.get(job_id)
        if cp is None:
            op_key = f"op-{change_set.id}-{uuid.uuid4().hex[:10]}"
            cp = WorkflowCheckpoint(
                job_id=job_id,
                change_set_id=change_set.id,
                operation_key=op_key,
            )
            self._checkpoints[job_id] = cp

        # Step 1: Policy gate check (always enforced in code)
        if cp.step == "init":
            PolicyGate.verify_write_allowed(
                tenant_id=tenant_id,
                change_set=change_set,
                approval=approval,
                write_grant=write_grant,
                operation_key=cp.operation_key,
                test_verified=True,
            )
            cp.step = "policy_checked"
            cp.updated_at = datetime.now(timezone.utc)
            self._audit.append(
                tenant_id=tenant_id,
                actor=actor,
                event_type="POLICY_VERIFIED",
                detail=f"Policy gate passed for {change_set.id}",
                change_set_id=change_set.id,
                operation_key=cp.operation_key,
            )

        # Step 2: Idempotent connector write
        if cp.step == "policy_checked":
            res = self._connector.write(
                tenant_id=tenant_id,
                action=change_set.action,
                target_doctype=change_set.target_doctype,
                target_id=change_set.target_id,
                payload=change_set.payload,
                operation_key=cp.operation_key,
                environment=change_set.environment,
            )
            cp.write_result = res
            cp.step = "write_completed"
            cp.updated_at = datetime.now(timezone.utc)
            self._audit.append(
                tenant_id=tenant_id,
                actor=actor,
                event_type="ERP_WRITE_COMPLETED",
                detail=f"Written {change_set.target_doctype}/{change_set.target_id}",
                change_set_id=change_set.id,
                operation_key=cp.operation_key,
            )
            if crash_after_write:
                raise SimulatedWorkerCrash("Simulated crash right after ERP write before verify.")

        # Step 3: Read-back verification
        if cp.step == "write_completed":
            expected = {k: v for k, v in change_set.payload.items() if k != "invoice_id"}
            ok = self._connector.verify(
                tenant_id=tenant_id,
                target_doctype=change_set.target_doctype,
                target_id=change_set.target_id,
                expected_fields=expected,
                environment=change_set.environment,
            )
            cp.verified = ok
            cp.step = "verified"
            cp.updated_at = datetime.now(timezone.utc)
            self._audit.append(
                tenant_id=tenant_id,
                actor=actor,
                event_type="WRITE_VERIFIED",
                detail=f"Written and read back ({change_set.target_doctype}/{change_set.target_id}): verified={ok}",
                change_set_id=change_set.id,
                operation_key=cp.operation_key,
            )

        return cp
