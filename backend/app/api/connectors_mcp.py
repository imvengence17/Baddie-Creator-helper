"""Dashboard, Integrations, Connections, and MCP Manager endpoints (/api/v1)."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_workspace_member
from app.core.database import get_db
from app.core.security import encrypt_secret
from app.integrations.registry import CONNECTOR_REGISTRY
from app.mcp.catalog import BADDIE_TOOL_CATALOG
from app.mcp.config_gen import CLIENT_PROFILES, generate_mcp_config
from app.mcp.executor import MCPExecutionError, execute_mcp_tool
from app.models import (
    Agent,
    AIClient,
    Approval,
    AuditLog,
    Connection,
    EncryptedSecret,
    Integration,
    MCPServer,
    MCPTool,
    User,
    Workflow,
    WorkflowRun,
)
from app.schemas.v1 import ConnectionCreate, MCPServerCreate, MCPToolCallRequest

dashboard_router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])
integrations_router = APIRouter(prefix="/api/v1/integrations", tags=["integrations"])
connections_router = APIRouter(prefix="/api/v1/connections", tags=["connections"])
mcp_router = APIRouter(prefix="/api/v1/mcp", tags=["mcp"])


async def sync_integrations_catalog(db: AsyncSession) -> None:
    """Ensure all CONNECTOR_REGISTRY entries exist in the integrations table."""
    existing = {i.provider_key: i for i in (await db.execute(select(Integration))).scalars().all()}
    changed = False
    for key, conn in CONNECTOR_REGISTRY.items():
        if key not in existing:
            m = conn.get_metadata()
            db.add(
                Integration(
                    provider_key=m.provider_key,
                    name=m.name,
                    category=m.category,
                    description=m.description,
                    connector_version=m.version,
                    auth_type=m.auth_type,
                    capabilities=conn.get_capabilities(),
                    required_scopes=m.required_scopes,
                )
            )
            changed = True
    if changed:
        await db.commit()


@dashboard_router.get("")
async def get_dashboard(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    await sync_integrations_catalog(db)

    integrations = (await db.execute(select(Integration))).scalars().all()
    connections = (await db.execute(select(Connection).where(Connection.workspace_id == workspace_id))).scalars().all()
    servers = (await db.execute(select(MCPServer).where(MCPServer.workspace_id == workspace_id))).scalars().all()
    workflows = (await db.execute(select(Workflow).where(Workflow.workspace_id == workspace_id))).scalars().all()
    runs = (await db.execute(select(WorkflowRun).where(WorkflowRun.workspace_id == workspace_id).order_by(WorkflowRun.created_at.desc()))).scalars().all()
    approvals = (await db.execute(select(Approval).where(Approval.workspace_id == workspace_id, Approval.decision == "pending"))).scalars().all()
    audits = (await db.execute(select(AuditLog).where(AuditLog.workspace_id == workspace_id).order_by(AuditLog.created_at.desc()).limit(10))).scalars().all()
    clients = (await db.execute(select(AIClient).where(AIClient.workspace_id == workspace_id))).scalars().all()

    return {
        "counts": {
            "total_integrations": len(integrations),
            "active_connections": len([c for c in connections if c.status in ("connected", "simulated")]),
            "connected_ai_clients": len(clients),
            "active_mcp_servers": len([s for s in servers if s.enabled]),
            "active_workflows": len(workflows),
            "successful_executions": len([r for r in runs if r.status == "succeeded"]),
            "failed_executions": len([r for r in runs if r.status == "failed"]),
            "pending_approvals": len(approvals),
        },
        "mcp_servers": servers,
        "pending_approvals": approvals[:5],
        "recent_activity": audits,
        "recent_runs": runs[:8],
    }


@integrations_router.get("")
async def list_integrations(
    category: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await sync_integrations_catalog(db)
    stmt = select(Integration)
    if category:
        stmt = stmt.where(Integration.category == category)
    return list((await db.execute(stmt.order_by(Integration.name.asc()))).scalars().all())


@connections_router.get("")
async def list_connections(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    rows = (
        await db.execute(
            select(Connection, Integration.provider_key, Integration.category)
            .join(Integration, Integration.id == Connection.integration_id)
            .where(Connection.workspace_id == workspace_id)
            .order_by(Connection.created_at.desc())
        )
    ).all()
    return [
        {
            "id": c.id,
            "workspace_id": c.workspace_id,
            "integration_id": c.integration_id,
            "provider_key": pkey,
            "category": cat,
            "display_name": c.display_name,
            "status": c.status,
            "is_simulated": c.is_simulated,
            "granted_scopes": c.granted_scopes,
            "last_health_check": c.last_health_check,
            "created_at": c.created_at,
        }
        for c, pkey, cat in rows
    ]


@connections_router.post("", status_code=status.HTTP_201_CREATED)
async def create_connection(
    payload: ConnectionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(payload.workspace_id, current_user, db, allowed_roles=("owner", "admin", "builder"))
    await sync_integrations_catalog(db)

    integ = (await db.execute(select(Integration).where(Integration.provider_key == payload.provider_key))).scalar_one_or_none()
    connector = CONNECTOR_REGISTRY.get(payload.provider_key)
    if not integ or not connector:
        raise HTTPException(status_code=404, detail="Integration not found.")

    res = await connector.connect(payload.credentials, use_simulated=payload.use_simulated)
    if res["status"] == "disconnected":
        raise HTTPException(status_code=400, detail=res.get("error", "Connection failed."))

    conn = Connection(
        workspace_id=payload.workspace_id,
        integration_id=integ.id,
        owner_id=current_user.id,
        display_name=payload.display_name or integ.name,
        status=res["status"],
        is_simulated=res["is_simulated"],
        granted_scopes=res.get("granted_scopes", []),
        last_health_check=datetime.now(timezone.utc),
    )
    db.add(conn)
    await db.flush()

    if payload.credentials:
        import json
        db.add(EncryptedSecret(connection_id=conn.id, ciphertext=encrypt_secret(json.dumps(payload.credentials))))

    db.add(AuditLog(workspace_id=payload.workspace_id, actor=current_user.email, action="CONNECTION_CREATED", target=payload.provider_key, result=conn.status))
    await db.commit()
    await db.refresh(conn)
    return conn


@connections_router.post("/{connection_id}/test")
async def test_connection(
    connection_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conn = (await db.execute(select(Connection).where(Connection.id == connection_id))).scalar_one_or_none()
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found.")
    await require_workspace_member(conn.workspace_id, current_user, db)
    integ = (await db.execute(select(Integration).where(Integration.id == conn.integration_id))).scalar_one()
    adapter = CONNECTOR_REGISTRY.get(integ.provider_key)
    hc = await adapter.health_check(conn.id, is_simulated=conn.is_simulated) if adapter else {"healthy": False}
    conn.last_health_check = datetime.now(timezone.utc)
    await db.commit()
    return hc


@connections_router.delete("/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_connection(
    connection_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conn = (await db.execute(select(Connection).where(Connection.id == connection_id))).scalar_one_or_none()
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found.")
    await require_workspace_member(conn.workspace_id, current_user, db, allowed_roles=("owner", "admin"))
    db.add(AuditLog(workspace_id=conn.workspace_id, actor=current_user.email, action="CONNECTION_DISCONNECTED", target=conn.id, result="success"))
    await db.delete(conn)
    await db.commit()


@mcp_router.get("/servers")
async def list_mcp_servers(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    return list((await db.execute(select(MCPServer).where(MCPServer.workspace_id == workspace_id))).scalars().all())


@mcp_router.post("/servers", status_code=status.HTTP_201_CREATED)
async def register_mcp_server(
    payload: MCPServerCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(payload.workspace_id, current_user, db, allowed_roles=("owner", "admin", "builder"))
    srv = MCPServer(**payload.model_dump(), status="active", enabled=True, last_checked_at=datetime.now(timezone.utc))
    db.add(srv)
    await db.flush()
    db.add(AuditLog(workspace_id=payload.workspace_id, actor=current_user.email, action="MCP_SERVER_REGISTERED", target=srv.id, result="success"))
    await db.commit()
    await db.refresh(srv)
    return srv


@mcp_router.post("/servers/{server_id}/test")
async def test_mcp_server(
    server_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    srv = (await db.execute(select(MCPServer).where(MCPServer.id == server_id))).scalar_one_or_none()
    if not srv:
        raise HTTPException(status_code=404, detail="MCP server not found.")
    await require_workspace_member(srv.workspace_id, current_user, db)
    srv.last_checked_at = datetime.now(timezone.utc)
    tools = (await db.execute(select(MCPTool).where(MCPTool.server_id == srv.id))).scalars().all()
    await db.commit()
    return {"healthy": srv.enabled, "server": srv.name, "transport": srv.transport, "discovered_tools": len(tools)}


@mcp_router.delete("/servers/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mcp_server(
    server_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    srv = (await db.execute(select(MCPServer).where(MCPServer.id == server_id))).scalar_one_or_none()
    if not srv:
        raise HTTPException(status_code=404, detail="MCP server not found.")
    await require_workspace_member(srv.workspace_id, current_user, db, allowed_roles=("owner", "admin"))
    await db.delete(srv)
    await db.commit()


@mcp_router.get("/tools")
async def list_mcp_tools(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    res = await db.execute(
        select(MCPTool)
        .join(MCPServer, MCPServer.id == MCPTool.server_id)
        .where(MCPServer.workspace_id == workspace_id)
        .order_by(MCPTool.category.asc(), MCPTool.tool_name.asc())
    )
    return list(res.scalars().all())


@mcp_router.post("/tools/call")
async def call_mcp_tool(
    payload: MCPToolCallRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await execute_mcp_tool(
            db=db,
            user=current_user,
            workspace_id=payload.workspace_id,
            tool_name=payload.tool_name,
            arguments=payload.arguments,
            approval_id=payload.approval_id,
        )
    except MCPExecutionError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message, **exc.extra},
        )


@mcp_router.get("/config/{client_type}")
async def get_client_config(
    client_type: str,
    workspace_id: str,
    transport: str = "streamable_http",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    return generate_mcp_config(client_type=client_type, transport=transport, workspace_id=workspace_id)
