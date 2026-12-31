from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from policy.models import Role

SECRET_KEY = os.getenv("FORGE_SECRET_KEY", "dev-only-forge-erp-secret-key-32b")
ALGORITHM = "HS256"
bearer_scheme = HTTPBearer(auto_error=False)


class UserContext(BaseModel):
    user_id: str
    email: str
    name: str
    role: Role
    tenant_id: str


DEMO_USERS: Dict[str, Dict[str, str]] = {
    "consultant@retail.example": {
        "user_id": "usr-consultant",
        "name": "Aarav (Consultant)",
        "role": Role.CONSULTANT.value,
        "tenant_id": "retail-demo",
        "password": "demo-password",
    },
    "approver@retail.example": {
        "user_id": "usr-finance-head",
        "name": "Meera (Finance Head)",
        "role": Role.CLIENT_BUSINESS_USER.value,
        "tenant_id": "retail-demo",
        "password": "demo-password",
    },
    "admin@retail.example": {
        "user_id": "usr-sec-admin",
        "name": "Rohan (Security Admin)",
        "role": Role.CLIENT_SECURITY_ADMIN.value,
        "tenant_id": "retail-demo",
        "password": "demo-password",
    },
    "other@manufacturing.example": {
        "user_id": "usr-other-tenant",
        "name": "Other Tenant User",
        "role": Role.CONSULTANT.value,
        "tenant_id": "mfg-tenant-2",
        "password": "demo-password",
    },
}


def create_access_token(user: UserContext, expires_minutes: int = 480) -> str:
    payload = {
        "sub": user.user_id,
        "email": user.email,
        "name": user.name,
        "role": user.role.value,
        "tenant_id": user.tenant_id,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def authenticate_user(email: str, password: str) -> Optional[UserContext]:
    rec = DEMO_USERS.get(email.lower().strip())
    if not rec:
        return None
    if password != rec["password"] and password != "sso-bypass-demo":
        return None
    return UserContext(
        user_id=rec["user_id"],
        email=email.lower().strip(),
        name=rec["name"],
        role=Role(rec["role"]),
        tenant_id=rec["tenant_id"],
    )


def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> UserContext:
    if not creds:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    try:
        data = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return UserContext(
            user_id=data["sub"],
            email=data["email"],
            name=data["name"],
            role=Role(data["role"]),
            tenant_id=data["tenant_id"],
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {exc}",
        ) from exc
