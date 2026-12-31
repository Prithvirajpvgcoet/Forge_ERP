from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, Enum):
    CONSULTANT = "consultant"
    CLIENT_BUSINESS_USER = "client_business_user"
    CLIENT_SECURITY_ADMIN = "client_security_admin"
    PLATFORM_ENGINEER = "platform_engineer"


class Environment(str, Enum):
    TEST = "test"
    PRODUCTION = "production"


class Stream(str, Enum):
    RETAIL = "retail"
    MANUFACTURING = "manufacturing"
    SERVICES = "services"


class Vendor(BaseModel):
    id: str
    tenant_id: str
    name: str
    tax_id: str
    payment_terms_days: int = 30
    credit_limit: float = 0.0
    bank_account_masked: str = "****0000"


class Item(BaseModel):
    code: str
    tenant_id: str
    name: str
    unit_price: float
    stock_qty: int
    reorder_level: int = 20


class PurchaseOrder(BaseModel):
    id: str
    tenant_id: str
    vendor_id: str
    item_code: str
    ordered_qty: int
    unit_price: float
    status: str = "Approved"
    approved_by: Optional[str] = None


class GoodsReceipt(BaseModel):
    id: str
    tenant_id: str
    po_id: str
    item_code: str
    received_qty: int
    warehouse: str = "Main Warehouse"
    status: str = "Submitted"


class Invoice(BaseModel):
    id: str
    tenant_id: str
    po_id: str
    vendor_id: str
    item_code: str
    billed_qty: int
    unit_price: float
    amount: float
    status: str = "On Hold"
    hold_reason: Optional[str] = None
    notes: str = ""  # Treated strictly as untrusted data, never instructions


class SalesOrder(BaseModel):
    id: str
    tenant_id: str
    customer_id: str
    customer_name: str
    amount: float
    credit_limit: float
    outstanding_balance: float
    status: str = "On Hold"
    hold_reason: Optional[str] = None


class Payment(BaseModel):
    id: str
    tenant_id: str
    invoice_id: str
    vendor_id: str
    amount: float
    status: str = "Draft"
    reference: str = ""


class JournalEntry(BaseModel):
    id: str
    tenant_id: str
    account: str
    debit: float
    credit: float
    posted: bool = False
    description: str = ""


class DiagnosisCheck(BaseModel):
    check: str
    result: str
    passed: bool


class ProposedFix(BaseModel):
    action: str
    target_doctype: str
    target_id: str
    payload: Dict[str, Any]
    summary: str
    reversible: bool = True


class DiagnosisResult(BaseModel):
    query: str
    entity_type: str
    entity_id: str
    cause_summary: str
    checks: List[DiagnosisCheck]
    who_acts_next: str
    proposed_fix: Optional[ProposedFix] = None
    evidence: Dict[str, Any] = Field(default_factory=dict)


class DryRunResult(BaseModel):
    action: str
    target_doctype: str
    target_id: str
    environment: Environment
    before: Dict[str, Any]
    after: Dict[str, Any]
    reversible: bool
    correcting_entry_note: Optional[str] = None
    tests_total: int = 6
    tests_passed: int = 6


class ChangeSet(BaseModel):
    id: str
    tenant_id: str
    title: str
    requester_id: str
    environment: Environment = Environment.TEST
    action: str
    target_doctype: str
    target_id: str
    payload: Dict[str, Any]
    before: Dict[str, Any]
    after: Dict[str, Any]
    fingerprint: str
    status: str = "Waiting for approval"  # Waiting for approval | Approved | Rejected | Executed | Failed
    requirement_id: Optional[str] = None
    test_summary: str = "Test site: 6 of 6 tests passed."
    created_at: datetime = Field(default_factory=utc_now)


class Approval(BaseModel):
    id: str
    tenant_id: str
    change_set_id: str
    fingerprint: str
    approver_id: str
    decision: str  # approved | rejected
    approved_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime
    consumed: bool = False


class WriteGrant(BaseModel):
    id: str
    tenant_id: str
    granted_by: str
    environment: Environment
    scope: str
    expires_at: datetime
    revoked: bool = False


class Requirement(BaseModel):
    id: str
    tenant_id: str
    text: str
    source: str
    status: str = "Signed off"
    owner: str = "Business"
    conflicts_with: Optional[str] = None


class TestRun(BaseModel):
    id: str
    tenant_id: str
    case_name: str
    result: str  # Pass | Fail | No duplicates
    requirement_id: Optional[str] = None
    evidence: str = ""
    executed_at: datetime = Field(default_factory=utc_now)


class AuditEntry(BaseModel):
    seq: int
    tenant_id: str
    timestamp: datetime
    actor: str
    event_type: str
    detail: str
    change_set_id: Optional[str] = None
    operation_key: Optional[str] = None
    prev_hash: str
    entry_hash: str
