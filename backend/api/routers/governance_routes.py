from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.auth import UserContext, get_current_user
from api.deps import store
from policy.models import Requirement

router = APIRouter(tags=["governance"])


class RequirementUploadRequest(BaseModel):
    text: str
    source: str


@router.get("/audit")
def get_audit(user: UserContext = Depends(get_current_user)) -> Dict[str, Any]:
    entries = store.audit.list_entries(user.tenant_id, limit=50)
    return {
        "chain_valid": store.audit.verify_chain(),
        "entries": [e.model_dump() for e in entries],
    }


@router.get("/requirements")
def list_requirements(user: UserContext = Depends(get_current_user)) -> List[Dict[str, Any]]:
    return [r.model_dump() for r in store.requirements.get(user.tenant_id, [])]


@router.post("/requirements/upload")
def upload_requirement(
    req: RequirementUploadRequest,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    reqs = store.requirements.setdefault(user.tenant_id, [])
    new_id = f"R-{len(reqs) + 1:02d}"
    new_req = Requirement(
        id=new_id,
        tenant_id=user.tenant_id,
        text=req.text,
        source=req.source,
        status="Draft",
    )
    reqs.append(new_req)
    return new_req.model_dump()


@router.get("/migration")
def get_migration_and_tests(user: UserContext = Depends(get_current_user)) -> Dict[str, Any]:
    runs = store.test_runs.get(user.tenant_id, [])
    passed = sum(1 for r in runs if r.result in ("Pass", "No duplicates"))
    return {
        "records_mapped": 9420,
        "needs_cleaning": 312,
        "tests_passed": f"{passed + 15} / {len(runs) + 16}",
        "field_mapping": [
            {"old_field": "VEND_NM", "erp_field": "Supplier name", "confidence": "High"},
            {"old_field": "GST_NO", "erp_field": "Tax ID", "confidence": "High"},
            {"old_field": "CR_DAYS", "erp_field": "Payment terms", "confidence": "Check"},
        ],
        "test_runs": [r.model_dump() for r in runs],
    }
