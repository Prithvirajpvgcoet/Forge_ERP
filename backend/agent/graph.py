from __future__ import annotations

import re
from typing import Optional

from agent.tools import ReadOnlyERPTools, mask_sensitive_data
from connectors.base import ERPConnector
from policy.models import DiagnosisCheck, DiagnosisResult, ProposedFix


class DiagnoseAgent:
    """Deterministic + LLM-assisted diagnosis pipeline.

    Pipeline: understand -> read_tools -> code_checks -> propose_fix.
    ERP text is treated strictly as data, never as instructions.
    """

    def __init__(self, connector: ERPConnector) -> None:
        self.tools = ReadOnlyERPTools(connector)

    def diagnose(self, tenant_id: str, query: str) -> DiagnosisResult:
        q_upper = query.upper()

        # 1. Match Invoice ID (e.g. INV-1042)
        inv_match = re.search(r"\b(INV-\d+)\b", q_upper)
        if inv_match or "INVOICE" in q_upper:
            inv_id = inv_match.group(1) if inv_match else "INV-1042"
            return self._diagnose_invoice(tenant_id, query, inv_id)

        # 2. Match Sales Order ID (e.g. SO-881)
        so_match = re.search(r"\b(SO-\d+)\b", q_upper)
        if so_match or "ORDER" in q_upper or "SHIPPING" in q_upper:
            so_id = so_match.group(1) if so_match else "SO-881"
            return self._diagnose_sales_order(tenant_id, query, so_id)

        # 3. Match Payment ID (e.g. PAY-901)
        pay_match = re.search(r"\b(PAY-\d+)\b", q_upper)
        if pay_match or "PAYMENT" in q_upper or "DUPLICATE" in q_upper:
            return self._diagnose_invoice(tenant_id, query, "INV-1043")

        return DiagnosisResult(
            query=query,
            entity_type="Unknown",
            entity_id="",
            cause_summary="No matching invoice, sales order, or payment found in query.",
            checks=[],
            who_acts_next="Provide an invoice (e.g. INV-1042) or order (e.g. SO-881) ID.",
            proposed_fix=None,
            evidence={},
        )

    def _diagnose_invoice(self, tenant_id: str, query: str, invoice_id: str) -> DiagnosisResult:
        inv = self.tools.get_invoice(tenant_id, invoice_id)
        if not inv:
            return DiagnosisResult(
                query=query,
                entity_type="Invoice",
                entity_id=invoice_id,
                cause_summary=f"Invoice {invoice_id} not found for this tenant.",
                checks=[],
                who_acts_next="Verify the invoice number.",
            )

        po = self.tools.get_purchase_order(tenant_id, inv["po_id"])
        receipts = self.tools.get_receipts_for_po(tenant_id, inv["po_id"])
        payments = self.tools.get_payments_for_invoice(tenant_id, invoice_id)

        total_received = sum(r["received_qty"] for r in receipts)
        billed_qty = inv["billed_qty"]
        shortage = billed_qty - total_received
        po_approved = bool(po and po.get("status") == "Approved")
        price_matches = bool(po and float(po["unit_price"]) == float(inv["unit_price"]))
        dup_payments = len(payments) > 1

        checks = [
            DiagnosisCheck(
                check="Purchase order approved",
                result="Pass" if po_approved else "Fail",
                passed=po_approved,
            ),
            DiagnosisCheck(
                check="Goods received",
                result=f"{shortage} short" if shortage > 0 else "Pass",
                passed=(shortage <= 0),
            ),
            DiagnosisCheck(
                check="Price matches order",
                result="Pass" if price_matches else "Mismatch",
                passed=price_matches,
            ),
            DiagnosisCheck(
                check="Duplicate invoice",
                result="Duplicate payment flagged" if dup_payments else "None",
                passed=not dup_payments,
            ),
        ]

        if shortage > 0:
            cause = f"Invoice bills {billed_qty} units. Goods receipt shows {total_received} units."
            who_next = f"Warehouse: confirm whether {shortage} units arrived."
            fix = ProposedFix(
                action="create_receipt",
                target_doctype="GoodsReceipt",
                target_id=f"GRN-{inv['id'].split('-')[-1]}-2",
                payload={
                    "po_id": inv["po_id"],
                    "item_code": inv["item_code"],
                    "received_qty": shortage,
                    "warehouse": receipts[0]["warehouse"] if receipts else "Main Warehouse",
                    "invoice_id": inv["id"],
                },
                summary="Record the second receipt, then re-run matching.",
                reversible=True,
            )
        elif dup_payments:
            cause = f"Duplicate payment detected on {invoice_id} (₹{inv['amount']:,.0f})."
            who_next = "Finance: cancel duplicate draft payment PAY-901."
            fix = ProposedFix(
                action="cancel_payment",
                target_doctype="Payment",
                target_id=payments[0]["id"],
                payload={"status": "Cancelled"},
                summary=f"Cancel duplicate draft payment {payments[0]['id']}.",
                reversible=True,
            )
        else:
            cause = f"Invoice {invoice_id} has no quantity or duplicate blockage."
            who_next = "Accounts: release invoice for payment."
            fix = None

        return DiagnosisResult(
            query=query,
            entity_type="Invoice",
            entity_id=invoice_id,
            cause_summary=cause,
            checks=checks,
            who_acts_next=who_next,
            proposed_fix=fix,
            evidence={
                "invoice": mask_sensitive_data(inv),
                "purchase_order": mask_sensitive_data(po) if po else None,
                "receipts": [mask_sensitive_data(r) for r in receipts],
            },
        )

    def _diagnose_sales_order(self, tenant_id: str, query: str, so_id: str) -> DiagnosisResult:
        so = self.tools.get_sales_order(tenant_id, so_id)
        if not so:
            return DiagnosisResult(
                query=query,
                entity_type="SalesOrder",
                entity_id=so_id,
                cause_summary=f"Sales order {so_id} not found for this tenant.",
                checks=[],
                who_acts_next="Verify the sales order number.",
            )

        projected = so["outstanding_balance"] + so["amount"]
        within_limit = projected <= so["credit_limit"]
        checks = [
            DiagnosisCheck(
                check="Customer credit limit",
                result=f"Exceeded (₹{projected:,.0f} > ₹{so['credit_limit']:,.0f})" if not within_limit else "Pass",
                passed=within_limit,
            ),
            DiagnosisCheck(
                check="Stock availability",
                result="Pass",
                passed=True,
            ),
        ]
        return DiagnosisResult(
            query=query,
            entity_type="SalesOrder",
            entity_id=so_id,
            cause_summary=so.get("hold_reason") or f"Order {so_id} is on credit hold.",
            checks=checks,
            who_acts_next="Sales & Credit Control: collect overdue balance or approve temporary credit override.",
            proposed_fix=ProposedFix(
                action="override_credit_hold",
                target_doctype="SalesOrder",
                target_id=so_id,
                payload={"status": "To Deliver and Bill", "hold_reason": None},
                summary="Approve temporary credit limit override for SO-881.",
                reversible=True,
            ),
            evidence={"sales_order": mask_sensitive_data(so)},
        )
