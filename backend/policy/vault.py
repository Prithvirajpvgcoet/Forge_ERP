from __future__ import annotations

import base64
import hashlib
import os
import secrets
from typing import Dict
from cryptography.fernet import Fernet


class SecretVault:
    """Encrypted in-memory + optional file-backed secret vault.

    Secrets are encrypted with Fernet at rest and referenced only by opaque
    `vault://...` handles. Only connectors may dereference them at call time.
    """

    def __init__(self, master_key: str | None = None) -> None:
        raw_key = master_key or os.getenv("FORGE_VAULT_KEY", "")
        if raw_key:
            digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
            fernet_key = base64.urlsafe_b64encode(digest)
        else:
            fernet_key = Fernet.generate_key()
        self._fernet = Fernet(fernet_key)
        self._store: Dict[str, bytes] = {}

    def put_secret(self, tenant_id: str, name: str, plaintext: str) -> str:
        token = self._fernet.encrypt(plaintext.encode("utf-8"))
        ref = f"vault://{tenant_id}/{name}/{secrets.token_hex(6)}"
        self._store[ref] = token
        return ref

    def get_secret(self, ref: str, *, caller_is_connector: bool = False) -> str:
        if not caller_is_connector:
            raise PermissionError("Only connectors may dereference vault secrets.")
        if ref not in self._store:
            raise KeyError(f"Secret reference not found: {ref}")
        return self._fernet.decrypt(self._store[ref]).decode("utf-8")

    def revoke_secret(self, ref: str) -> None:
        self._store.pop(ref, None)

    def has_secret(self, ref: str) -> bool:
        return ref in self._store
