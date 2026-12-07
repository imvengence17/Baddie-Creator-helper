"""BADDIE FastAPI Entrypoint (/api/v1)."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth_workspaces import auth_router, workspaces_router
from app.api.connectors_mcp import connections_router, dashboard_router, integrations_router, mcp_router
from app.api.governance_monitoring import approvals_router, keys_router, monitoring_router, webhooks_router
from app.api.oauth import oauth_router
from app.api.workflows_agents import agents_router, runs_router, workflows_router
from app.core.config import get_settings
from app.core.database import init_db

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="BADDIE",
    version="1.0.0",
    description="Universal AI Integration, MCP Management & Automation Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth_router,
    workspaces_router,
    dashboard_router,
    integrations_router,
    connections_router,
    mcp_router,
    workflows_router,
    runs_router,
    agents_router,
    approvals_router,
    keys_router,
    webhooks_router,
    monitoring_router,
    oauth_router,
):
    app.include_router(router)


@app.get("/api/v1/health")
async def health():
    return {"status": "ok", "service": "baddie-api"}
