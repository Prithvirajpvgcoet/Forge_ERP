from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from policy.models import DryRunResult, Environment


class ERPConnector(ABC):
    """Common connector contract: read, dry_run, write, verify, reverse."""

    @abstractmethod
    def read(self, tenant_id: str, doctype: str, record_id: Optional[str] = None) -> Any:
        """Read one record or list records of a doctype for a tenant."""

    @abstractmethod
    def dry_run(
        self,
        tenant_id: str,
        action: str,
        target_doctype: str,
        target_id: str,
        payload: Dict[str, Any],
        environment: Environment = Environment.TEST,
    ) -> DryRunResult:
        """Simulate the exact change without mutating the ERP."""

    @abstractmethod
    def write(
        self,
        tenant_id: str,
        action: str,
        target_doctype: str,
        target_id: str,
        payload: Dict[str, Any],
        operation_key: str,
        environment: Environment = Environment.TEST,
    ) -> Dict[str, Any]:
        """Execute an idempotent write with a unique operation_key."""

    @abstractmethod
    def verify(
        self,
        tenant_id: str,
        target_doctype: str,
        target_id: str,
        expected_fields: Dict[str, Any],
        environment: Environment = Environment.TEST,
    ) -> bool:
        """Read back the record and verify expected state."""

    @abstractmethod
    def reverse(
        self,
        tenant_id: str,
        target_doctype: str,
        target_id: str,
        reason: str,
        operation_key: str,
        environment: Environment = Environment.TEST,
    ) -> Dict[str, Any]:
        """Undo a reversible write or propose a correcting entry when irreversible."""
