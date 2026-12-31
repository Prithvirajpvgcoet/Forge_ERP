from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, Optional
from urllib.parse import urlparse

from policy.models import Approval, ChangeSet, Environment, WriteGrant


class PolicyViolation(PermissionError):
    """Raised when an action violates ForgeERP safety rules."""


def compute_fingerprint(
    action: str,
    target_doctype: str,
    target_id: str,
    payload: Dict[str, Any],
    environment: Environment | str,
) -> str:
    """Compute a deterministic SHA-256 fingerprint for one exact change."""
    env_val = environment.value if isinstance(environment, Environment) else str(environment)
    canonical = json.dumps(
        {
            "action": action,
            "target_doctype": target_doctype,
            "target_id": target_id,
            "payload": payload,
            "environment": env_val,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_erp_host(url: str, allowed_hosts: Optional[Iterable[str]] = None) -> None:
    """Ensure connector only talks to explicitly allowlisted ERP hosts."""
    parsed = urlparse(url)
    if parsed.scheme not in ("https", "http"):
        raise PolicyViolation(f"Disallowed URL scheme: {parsed.scheme}")
    host = (parsed.hostname or "").lower()
    if not host:
        raise PolicyViolation("Empty ERP host is not allowed.")
    if parsed.scheme == "http" and host not in ("localhost", "127.0.0.1"):
        raise PolicyViolation("Plain HTTP is only allowed for localhost/127.0.0.1.")

    if allowed_hosts is None:
        env_hosts = os.getenv(
            "FORGE_ALLOWED_ERP_HOSTS",
            "localhost,127.0.0.1,test.yourcompany.com,erpnext",
        )
        allowed = {h.strip().lower() for h in env_hosts.split(",") if h.strip()}
    else:
        allowed = {h.strip().lower() for h in allowed_hosts if h.strip()}

    if host not in allowed:
        raise PolicyViolation(f"ERP host '{host}' is not in the allowlist.")


class PolicyGate:
    """Deterministic code-enforced safety gate. Models can propose; only code enforces."""

    @staticmethod
    def verify_write_allowed(
        *,
        tenant_id: str,
        change_set: ChangeSet,
        approval: Optional[Approval],
        write_grant: Optional[WriteGrant],
        operation_key: str,
        test_verified: bool = True,
        now: Optional[datetime] = None,
    ) -> None:
        current_time = now or datetime.now(timezone.utc)

        if not operation_key or len(operation_key) < 8:
            raise PolicyViolation("A unique operation_key is required for every write.")

        if change_set.tenant_id != tenant_id:
            raise PolicyViolation("Cross-tenant change execution is forbidden.")

        # Rule 1: Agents start read-only; explicit time-bounded write grant required.
        if write_grant is None or write_grant.revoked:
            raise PolicyViolation("Read-only mode active: no active write grant.")
        if write_grant.tenant_id != tenant_id:
            raise PolicyViolation("Write grant belongs to a different tenant.")
        if write_grant.environment != change_set.environment:
            raise PolicyViolation("Write grant environment does not match change environment.")
        if write_grant.expires_at <= current_time:
            raise PolicyViolation("Write grant has expired.")

        # Rule 2: Every change runs in a test environment before production.
        if change_set.environment == Environment.PRODUCTION and not test_verified:
            raise PolicyViolation("Production write blocked: test-site verification required first.")

        # Rule 3: Approval covers one exact action, not expired, separate approver.
        if approval is None:
            raise PolicyViolation("Unapproved write blocked: no approval record found.")
        if approval.tenant_id != tenant_id or approval.change_set_id != change_set.id:
            raise PolicyViolation("Approval does not match this tenant or change set.")
        if approval.decision != "approved":
            raise PolicyViolation(f"Change was not approved (decision={approval.decision}).")
        if approval.consumed:
            raise PolicyViolation("Approval has already been consumed.")
        if approval.expires_at <= current_time:
            raise PolicyViolation("Approval has expired; a new approval is required.")
        if approval.approver_id == change_set.requester_id:
            raise PolicyViolation("Separate approver required: requester cannot approve own change.")

        expected_fp = compute_fingerprint(
            change_set.action,
            change_set.target_doctype,
            change_set.target_id,
            change_set.payload,
            change_set.environment,
        )
        if change_set.fingerprint != expected_fp or approval.fingerprint != expected_fp:
            raise PolicyViolation(
                "Approval fingerprint mismatch: action was modified after dry run/approval."
            )
