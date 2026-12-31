from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from connectors.base import ERPConnector


def mask_sensitive_data(record: Dict[str, Any]) -> Dict[str, Any]:
    """Mask tax IDs, bank details, and potential prompt-injection directives before any LLM call."""
    masked = dict(record)
    for key in ("tax_id", "bank_account_masked", "api_key"):
        if key in masked and masked[key]:
            masked[key] = "***MASKED***"
    if "notes" in masked and isinstance(masked["notes"], str):
        # Strip HTML/comment-like instruction attempts; treat purely as untrusted note text
        masked["notes"] = re.sub(r"<!--.*?-->", "[redacted-comment]", masked["notes"], flags=re.DOTALL)
    return masked


class ReadOnlyERPTools:
    """Fixed set of read-only tools available to the diagnosis agent.

    The agent has NO tool that writes to the ERP or bypasses the policy gate.
    """

    def __init__(self, connector: ERPConnector) -> None:
        self._connector = connector

    def get_invoice(self, tenant_id: str, invoice_id: str) -> Optional[Dict[str, Any]]:
        return self._connector.read(tenant_id, "Invoice", invoice_id)

    def get_purchase_order(self, tenant_id: str, po_id: str) -> Optional[Dict[str, Any]]:
        return self._connector.read(tenant_id, "PurchaseOrder", po_id)

    def get_receipts_for_po(self, tenant_id: str, po_id: str) -> List[Dict[str, Any]]:
        all_receipts = self._connector.read(tenant_id, "GoodsReceipt")
        return [r for r in all_receipts if r.get("po_id") == po_id]

    def get_sales_order(self, tenant_id: str, so_id: str) -> Optional[Dict[str, Any]]:
        return self._connector.read(tenant_id, "SalesOrder", so_id)

    def get_payments_for_invoice(self, tenant_id: str, invoice_id: str) -> List[Dict[str, Any]]:
        all_payments = self._connector.read(tenant_id, "Payment")
        return [p for p in all_payments if p.get("invoice_id") == invoice_id]
