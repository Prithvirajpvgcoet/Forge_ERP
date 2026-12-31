from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from api.auth import UserContext, get_current_user
from api.deps import store
from policy.gate import PolicyViolation, validate_erp_host
from policy.models import Environment

router = APIRouter(tags=["workspace"])


class WorkspaceSetupRequest(BaseModel):
    streams: List[str]
    erp: str = "ERPNext"
    test_site_url: str
    api_key: Optional[str] = None


@router.post("/workspace/setup")
def setup_workspace(
    req: WorkspaceSetupRequest,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        validate_erp_host(req.test_site_url)
    except PolicyViolation as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    vault_ref = None
    if req.api_key:
        vault_ref = store.vault.put_secret(user.tenant_id, "erpnext_api_key", req.api_key)

    cfg = {
        "streams": req.streams,
        "erp": req.erp,
        "test_site_url": req.test_site_url,
        "vault_ref": vault_ref,
        "mode": "Read-only",
    }
    store.workspace_configs[user.tenant_id] = cfg
    store.audit.append(
        tenant_id=user.tenant_id,
        actor=user.email,
        event_type="WORKSPACE_CONNECTED",
        detail=f"Connected {req.erp} at {req.test_site_url} in Read-only mode",
    )
    return {
        "status": "connected",
        "config": {k: v for k, v in cfg.items() if k != "vault_ref"},
        "vault_ref_stored": bool(vault_ref),
    }


@router.get("/dashboard")
def get_dashboard(user: UserContext = Depends(get_current_user)) -> Dict[str, Any]:
    tid = user.tenant_id
    pending_approvals = [
        c for c in store.change_sets.values()
        if c.tenant_id == tid and c.status == "Waiting for approval"
    ]
    grant = store.get_active_write_grant(tid, Environment.TEST)
    return {
        "tenant_id": tid,
        "mode": "Write-enabled (Test)" if grant else "Read-only",
        "stats": {
            "stuck_transactions": 23,
            "stockout_risks": 8,
            "unreconciled_items": 41,
            "awaiting_approval": len(pending_approvals) + 4,
        },
        "problems": [
            {"id": "INV-1042", "problem": "Invoice INV-1042 on hold", "impact": "₹4.8 lakh", "owner": "Accounts", "badge": "Blocked", "query": "Why is invoice INV-1042 on hold?"},
            {"id": "SO-881", "problem": "Order SO-881 not shipping", "impact": "₹2.1 lakh", "owner": "Sales", "badge": "Credit limit", "query": "Why is order SO-881 not shipping?"},
            {"id": "INV-1043", "problem": "Duplicate vendor payment", "impact": "₹90,000", "owner": "Finance", "badge": "Review", "query": "Why is payment PAY-901 on hold?"},
            {"id": "SKU-LOW", "problem": "Low stock: 8 items", "impact": "Lost sales", "owner": "Purchase", "badge": "Forecast", "query": "Why is invoice INV-1042 on hold?"},
        ],
        "month_end_close": [
            {"label": "Bank reconciliation", "status": "Done"},
            {"label": "Unposted entries: 12", "status": "Open"},
            {"label": "Accruals", "status": "Open"},
        ],
    }
