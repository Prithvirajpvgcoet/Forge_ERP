from __future__ import annotations

from typing import Any, Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.deps import store
from api.routers import (
    auth_routes,
    changes_routes,
    governance_routes,
    operations_routes,
    workspace_routes,
)


def create_app() -> FastAPI:
    application = FastAPI(title="ForgeERP API", version="0.1.0")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(auth_routes.router)
    application.include_router(workspace_routes.router)
    application.include_router(operations_routes.router)
    application.include_router(changes_routes.router)
    application.include_router(governance_routes.router)

    @application.get("/health")
    def health() -> Dict[str, Any]:
        return {"status": "ok", "audit_chain_valid": store.audit.verify_chain()}

    return application


app = create_app()
