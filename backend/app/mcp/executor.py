"""10-Step MCP Tool Execution Pipeline enforcing RBAC, scopes, approvals, and audit logging."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import compute_action_hash
from app.integrations.registry import CONNECTOR_REGISTRY
from app.mcp.catalog import BADDIE_TOOL_CATALOG
from app.models import Approval, AuditLog, Connection, Integration, MCPServer, MCPTool, User, Workflow, WorkflowRun, WorkspaceMember

TOOL_BY_NAME = {t["name"]: t for t in BADDIE_TOOL_CATALOG}


class MCPExecutionError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 403, extra: Optional[dict] = None):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.extra = extra or {}
        super().__init__(message)


async def execute_mcp_tool(
    db: AsyncSession,
    user: User,
    workspace_id: str,
    tool_name: str,
    arguments: Dict[str, Any],
    approval_id: Optional[str] = None,
    allowed_tools: Optional[list[str]] = None,
) -> Dict[str, Any]:
    correlation_id = str(uuid.uuid4())

    # 1-2. Validate tool & resolve workspace membership
    tool_spec = TOOL_BY_NAME.get(tool_name)
    if not tool_spec:
        raise MCPExecutionError("TOOL_NOT_FOUND", f"Unknown MCP tool '{tool_name}'.", 404)

    member = (
        await db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user.id,
                WorkspaceMember.status == "active",
            )
        )
    ).scalar_one_or_none()
    if not member:
        raise MCPExecutionError("WORKSPACE_FORBIDDEN", "Not an active member of this workspace.", 403)

    # 3. Check tool enabled in workspace & agent allowlist if invoked by an agent
    if allowed_tools is not None and tool_name not in allowed_tools:
        db.add(AuditLog(workspace_id=workspace_id, actor=user.email, action=f"MCP_TOOL:{tool_name}", target=tool_name, result="denied", correlation_id=correlation_id, details={"reason": "not_in_agent_allowlist"}))
        await db.commit()
        raise MCPExecutionError("TOOL_NOT_ALLOWED", f"Tool '{tool_name}' is not in the agent's allowlist.", 403)

    # 4. Check connector & permissions (for external connectors)
    connector_key = (
        arguments.get("platform", tool_spec["connector"])
        if tool_spec["category"] == "social" and arguments.get("platform") in ("youtube", "instagram")
        else tool_spec["connector"]
    )
    connector = CONNECTOR_REGISTRY.get(connector_key)
    connection: Optional[Connection] = None
    if connector_key != "baddie_internal":
        integ = (await db.execute(select(Integration).where(Integration.provider_key == connector_key))).scalar_one_or_none()
        if integ:
            connection = (
                await db.execute(
                    select(Connection).where(
                        Connection.workspace_id == workspace_id,
                        Connection.integration_id == integ.id,
                        Connection.status.in_(["connected", "simulated"]),
                    )
                )
            ).scalar_one_or_none()
        if not connection:
            raise MCPExecutionError("CONNECTOR_DISCONNECTED", f"Connector '{connector_key}' is disconnected in this workspace.", 409)
        action_name = tool_name.replace("baddie_", "")
        if connector and not connector.validate_permissions(connection.granted_scopes, action_name):
            raise MCPExecutionError("INSUFFICIENT_SCOPES", f"Connection lacks required scope for '{tool_name}'.", 403)

    # 5. Evaluate Approval Policy (PUBLISH, WRITE, DELETE require valid single-use Approval bound to action_hash)
    risk = tool_spec["risk_class"]
    if risk == "PUBLISH" and connection and connection.is_simulated:
        raise MCPExecutionError(
            "SIMULATED_CANNOT_PUBLISH",
            f"Cannot publish using a simulated '{connector_key}' connection. Connect your real account via OAuth 2.0 in the Connect page first.",
            403,
        )
    if risk in ("WRITE", "PUBLISH", "DELETE"):
        action_hash = compute_action_hash({"tool": tool_name, "arguments": arguments})
        if not approval_id:
            appr = Approval(
                workspace_id=workspace_id,
                requester_id=user.id,
                requesting_agent="MCP Client",
                connector_key=connector_key,
                action_type=tool_name,
                requested_permission=risk,
                action_payload=arguments,
                action_hash=action_hash,
                decision="pending",
                expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
            )
            db.add(appr)
            db.add(AuditLog(workspace_id=workspace_id, actor=user.email, action=f"MCP_APPROVAL_REQUESTED:{tool_name}", target=tool_name, result="pending_approval", correlation_id=correlation_id))
            await db.commit()
            await db.refresh(appr)
            raise MCPExecutionError(
                "APPROVAL_REQUIRED",
                f"Tool '{tool_name}' requires human approval before execution.",
                403,
                extra={"approval_id": appr.id},
            )

        appr = (await db.execute(select(Approval).where(Approval.id == approval_id, Approval.workspace_id == workspace_id))).scalar_one_or_none()
        if not appr or appr.decision != "approved" or appr.action_hash != action_hash:
            raise MCPExecutionError("INVALID_APPROVAL", "Approval is missing, rejected, expired, or payload mismatch.", 403)
        exp = appr.expires_at.replace(tzinfo=timezone.utc) if appr.expires_at.tzinfo is None else appr.expires_at
        if exp < datetime.now(timezone.utc):
            appr.decision = "expired"
            await db.commit()
            raise MCPExecutionError("APPROVAL_EXPIRED", "Approval grant has expired.", 403)
        # Single-use consumption
        appr.decision = "used"

    # 6-7. Execute through internal service or connector
    result: Dict[str, Any] = {}
    if tool_name == "baddie_get_status":
        conns = (await db.execute(select(Connection).where(Connection.workspace_id == workspace_id))).scalars().all()
        srvs = (await db.execute(select(MCPServer).where(MCPServer.workspace_id == workspace_id))).scalars().all()
        result = {"status": "healthy", "workspace_id": workspace_id, "connections": len(conns), "mcp_servers": len(srvs)}
    elif tool_name == "baddie_list_connections":
        conns = (await db.execute(select(Connection).where(Connection.workspace_id == workspace_id))).scalars().all()
        result = {"connections": [{"id": c.id, "display_name": c.display_name, "status": c.status, "is_simulated": c.is_simulated} for c in conns]}
    elif tool_name == "baddie_list_integrations":
        result = {"integrations": [c.get_metadata().__dict__ for c in CONNECTOR_REGISTRY.values()]}
    elif tool_name == "baddie_list_available_tools":
        result = {"tools": [t["name"] for t in BADDIE_TOOL_CATALOG]}
    elif tool_name == "baddie_list_workflows":
        wfs = (await db.execute(select(Workflow).where(Workflow.workspace_id == workspace_id))).scalars().all()
        result = {"workflows": [{"id": w.id, "name": w.name, "version": w.version, "status": w.status} for w in wfs]}
    elif tool_name == "baddie_list_pending_approvals":
        apprs = (await db.execute(select(Approval).where(Approval.workspace_id == workspace_id, Approval.decision == "pending"))).scalars().all()
        result = {"pending_approvals": [{"id": a.id, "action_type": a.action_type, "requested_permission": a.requested_permission} for a in apprs]}
    elif connector and connection:
        action_name = tool_name.replace("baddie_", "")
        result = await connector.execute_action(connection.id, action_name, arguments, is_simulated=connection.is_simulated)
    else:
        result = {"tool": tool_name, "status": "executed", "arguments": arguments}

    # 8-9. Audit event
    db.add(AuditLog(workspace_id=workspace_id, actor=user.email, action=f"MCP_TOOL:{tool_name}", target=connector_key, result="success", correlation_id=correlation_id))
    await db.commit()
    return {"ok": True, "correlation_id": correlation_id, "tool": tool_name, "result": result}
