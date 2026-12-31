from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from api.auth import UserContext, get_current_user
from api.deps import store
from policy.gate import PolicyViolation, compute_fingerprint
from policy.models import Approval, ChangeSet, Environment, WriteGrant, utc_now

router = APIRouter(tags=["changes"])


class DryRunRequest(BaseModel):
    title: str
    action: str
    target_doctype: str
    target_id: str
    payload: Dict[str, Any]
    environment: Environment = Environment.TEST
    requirement_id: Optional[str] = None


class WriteGrantRequest(BaseModel):
    environment: Environment = Environment.TEST
    scope: str = "test-site-fixes"
    duration_minutes: int = 30


@router.get("/changes")
def list_changes(user: UserContext = Depends(get_current_user)) -> List[Dict[str, Any]]:
    return [
        c.model_dump()
        for c in store.change_sets.values()
        if c.tenant_id == user.tenant_id
    ]


@router.post("/changes/dry-run")
def create_dry_run_change(
    req: DryRunRequest,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    dry = store.connector.dry_run(
        user.tenant_id,
        req.action,
        req.target_doctype,
        req.target_id,
        req.payload,
        req.environment,
    )
    fp = compute_fingerprint(
        req.action,
        req.target_doctype,
        req.target_id,
        req.payload,
        req.environment,
    )
    cs_id = f"CR-{uuid.uuid4().hex[:4].upper()}"
    cs = ChangeSet(
        id=cs_id,
        tenant_id=user.tenant_id,
        title=req.title,
        requester_id=user.user_id,
        environment=req.environment,
        action=req.action,
        target_doctype=req.target_doctype,
        target_id=req.target_id,
        payload=req.payload,
        before=dry.before,
        after=dry.after,
        fingerprint=fp,
        requirement_id=req.requirement_id,
    )
    store.change_sets[cs_id] = cs
    store.audit.append(
        tenant_id=user.tenant_id,
        actor=user.email,
        event_type="DRY_RUN_PREPARED",
        detail=f"Prepared dry run {cs_id}: {req.title}",
        change_set_id=cs_id,
    )
    return cs.model_dump()


@router.post("/write-grants")
def grant_write_access(
    req: WriteGrantRequest,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    grant = WriteGrant(
        id=f"WG-{uuid.uuid4().hex[:6].upper()}",
        tenant_id=user.tenant_id,
        granted_by=user.user_id,
        environment=req.environment,
        scope=req.scope,
        expires_at=utc_now() + timedelta(minutes=req.duration_minutes),
    )
    store.write_grants.setdefault(user.tenant_id, []).append(grant)
    store.audit.append(
        tenant_id=user.tenant_id,
        actor=user.email,
        event_type="WRITE_ACCESS_GRANTED",
        detail=f"Write access granted on {req.environment.value} for {req.duration_minutes}m",
    )
    return grant.model_dump()


@router.post("/changes/{change_id}/approve")
def approve_change(
    change_id: str,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    cs = store.change_sets.get(change_id)
    if not cs or cs.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Change set not found.")
    if cs.requester_id == user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Separate approver required: requester cannot approve their own change.",
        )

    approval = Approval(
        id=f"APR-{uuid.uuid4().hex[:6].upper()}",
        tenant_id=user.tenant_id,
        change_set_id=cs.id,
        fingerprint=cs.fingerprint,
        approver_id=user.user_id,
        decision="approved",
        expires_at=utc_now() + timedelta(hours=24),
    )
    store.approvals[cs.id] = approval
    cs.status = "Approved"
    store.audit.append(
        tenant_id=user.tenant_id,
        actor=user.email,
        event_type="CHANGE_APPROVED",
        detail=f"Approved {cs.id} (fingerprint {cs.fingerprint[:10]}...)",
        change_set_id=cs.id,
    )
    return {"change_set": cs.model_dump(), "approval": approval.model_dump()}


@router.post("/changes/{change_id}/reject")
def reject_change(
    change_id: str,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    cs = store.change_sets.get(change_id)
    if not cs or cs.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Change set not found.")
    cs.status = "Rejected"
    store.audit.append(
        tenant_id=user.tenant_id,
        actor=user.email,
        event_type="CHANGE_REJECTED",
        detail=f"Rejected {cs.id}",
        change_set_id=cs.id,
    )
    return {"change_set": cs.model_dump()}


@router.post("/changes/{change_id}/execute")
def execute_change(
    change_id: str,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    cs = store.change_sets.get(change_id)
    if not cs or cs.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Change set not found.")

    approval = store.approvals.get(cs.id)
    grant = store.get_active_write_grant(user.tenant_id, cs.environment)
    try:
        cp = store.workflow.start_or_resume(
            job_id=f"job-{cs.id}",
            tenant_id=user.tenant_id,
            change_set=cs,
            approval=approval,
            write_grant=grant,
            actor=user.email,
        )
    except PolicyViolation as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    if approval:
        approval.consumed = True
    cs.status = "Executed"
    return {
        "status": "executed",
        "step": cp.step,
        "verified": cp.verified,
        "operation_key": cp.operation_key,
        "write_result": cp.write_result,
    }
