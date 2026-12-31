from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from policy.models import AuditEntry


class AuditLog:
    """Append-only, hash-chained audit log backed by SQLite."""

    GENESIS_HASH = "0" * 64

    def __init__(self, db_path: str = ":memory:") -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_log (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    tenant_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    change_set_id TEXT,
                    operation_key TEXT,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _compute_hash(
        *,
        tenant_id: str,
        timestamp: str,
        actor: str,
        event_type: str,
        detail: str,
        change_set_id: Optional[str],
        operation_key: Optional[str],
        prev_hash: str,
    ) -> str:
        payload = json.dumps(
            {
                "tenant_id": tenant_id,
                "timestamp": timestamp,
                "actor": actor,
                "event_type": event_type,
                "detail": detail,
                "change_set_id": change_set_id,
                "operation_key": operation_key,
                "prev_hash": prev_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def append(
        self,
        *,
        tenant_id: str,
        actor: str,
        event_type: str,
        detail: str,
        change_set_id: Optional[str] = None,
        operation_key: Optional[str] = None,
    ) -> AuditEntry:
        with self._lock:
            row = self._conn.execute(
                "SELECT entry_hash FROM audit_log ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            prev_hash = row["entry_hash"] if row else self.GENESIS_HASH
            ts = datetime.now(timezone.utc).isoformat()
            entry_hash = self._compute_hash(
                tenant_id=tenant_id,
                timestamp=ts,
                actor=actor,
                event_type=event_type,
                detail=detail,
                change_set_id=change_set_id,
                operation_key=operation_key,
                prev_hash=prev_hash,
            )
            with self._conn:
                cur = self._conn.execute(
                    """
                    INSERT INTO audit_log (
                        tenant_id, timestamp, actor, event_type, detail,
                        change_set_id, operation_key, prev_hash, entry_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tenant_id,
                        ts,
                        actor,
                        event_type,
                        detail,
                        change_set_id,
                        operation_key,
                        prev_hash,
                        entry_hash,
                    ),
                )
                seq = cur.lastrowid
            return AuditEntry(
                seq=seq,
                tenant_id=tenant_id,
                timestamp=datetime.fromisoformat(ts),
                actor=actor,
                event_type=event_type,
                detail=detail,
                change_set_id=change_set_id,
                operation_key=operation_key,
                prev_hash=prev_hash,
                entry_hash=entry_hash,
            )

    def list_entries(self, tenant_id: str, limit: int = 100) -> List[AuditEntry]:
        rows = self._conn.execute(
            """
            SELECT seq, tenant_id, timestamp, actor, event_type, detail,
                   change_set_id, operation_key, prev_hash, entry_hash
            FROM audit_log
            WHERE tenant_id = ?
            ORDER BY seq DESC
            LIMIT ?
            """,
            (tenant_id, limit),
        ).fetchall()
        return [
            AuditEntry(
                seq=r["seq"],
                tenant_id=r["tenant_id"],
                timestamp=datetime.fromisoformat(r["timestamp"]),
                actor=r["actor"],
                event_type=r["event_type"],
                detail=r["detail"],
                change_set_id=r["change_set_id"],
                operation_key=r["operation_key"],
                prev_hash=r["prev_hash"],
                entry_hash=r["entry_hash"],
            )
            for r in rows
        ]

    def verify_chain(self) -> bool:
        rows = self._conn.execute(
            "SELECT * FROM audit_log ORDER BY seq ASC"
        ).fetchall()
        expected_prev = self.GENESIS_HASH
        for r in rows:
            if r["prev_hash"] != expected_prev:
                return False
            recomputed = self._compute_hash(
                tenant_id=r["tenant_id"],
                timestamp=r["timestamp"],
                actor=r["actor"],
                event_type=r["event_type"],
                detail=r["detail"],
                change_set_id=r["change_set_id"],
                operation_key=r["operation_key"],
                prev_hash=r["prev_hash"],
            )
            if r["entry_hash"] != recomputed:
                return False
            expected_prev = r["entry_hash"]
        return True
