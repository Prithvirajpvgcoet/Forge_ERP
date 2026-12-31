from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.auth import UserContext, get_current_user
from api.deps import store

router = APIRouter(tags=["operations"])


class DiagnoseRequest(BaseModel):
    query: str


class ReportQuestionRequest(BaseModel):
    question: str


@router.post("/diagnose")
def diagnose(
    req: DiagnoseRequest,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    result = store.agent.diagnose(user.tenant_id, req.query)
    store.audit.append(
        tenant_id=user.tenant_id,
        actor=user.email,
        event_type="DIAGNOSIS_RUN",
        detail=f"Diagnosed '{req.query}' -> {result.entity_type} {result.entity_id}",
    )
    return result.model_dump()


@router.post("/reports/ask")
def ask_data(
    req: ReportQuestionRequest,
    user: UserContext = Depends(get_current_user),
) -> Dict[str, Any]:
    return {
        "question": req.question,
        "title": "Overdue receivables by region",
        "read_only": True,
        "definition": "past due date",
        "bars": [
            {"region": "West", "value": 8.4, "label": "₹8.4 lakh"},
            {"region": "North", "value": 6.1, "label": "₹6.1 lakh"},
            {"region": "South", "value": 4.0, "label": "₹4.0 lakh"},
            {"region": "East", "value": 2.3, "label": "₹2.3 lakh"},
        ],
    }
