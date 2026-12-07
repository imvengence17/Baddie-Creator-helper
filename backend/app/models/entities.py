"""All 17 normalized SQLAlchemy models for BADDIE."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class UUIDTimestampMixin:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class User(Base, UUIDTimestampMixin):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)
    preferences: Mapped[dict] = mapped_column(JSON, default=lambda: {"theme": "dark"}, nullable=False)


class Workspace(Base, UUIDTimestampMixin):
    __tablename__ = "workspaces"
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    settings: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class WorkspaceMember(Base, UUIDTimestampMixin):
    __tablename__ = "workspace_members"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(40), default="owner", nullable=False)  # owner|admin|builder|operator|viewer
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)
    __table_args__ = (UniqueConstraint("workspace_id", "user_id", name="uq_workspace_user"),)


class AIClient(Base, UUIDTimestampMixin):
    __tablename__ = "ai_clients"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    client_type: Mapped[str] = mapped_column(String(80), nullable=False)  # antigravity|claude|cursor|gemini
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    compatibility_profile: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class Integration(Base, UUIDTimestampMixin):
    __tablename__ = "integrations"
    provider_key: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    connector_version: Mapped[str] = mapped_column(String(40), default="1.0.0", nullable=False)
    auth_type: Mapped[str] = mapped_column(String(40), default="oauth2", nullable=False)
    capabilities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    required_scopes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)


class Connection(Base, UUIDTimestampMixin):
    __tablename__ = "connections"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    integration_id: Mapped[str] = mapped_column(ForeignKey("integrations.id", ondelete="CASCADE"), index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="disconnected", nullable=False)  # simulated|configured|connected|degraded|disconnected
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    granted_scopes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    last_health_check: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class EncryptedSecret(Base, UUIDTimestampMixin):
    __tablename__ = "encrypted_secrets"
    connection_id: Mapped[str] = mapped_column(ForeignKey("connections.id", ondelete="CASCADE"), unique=True, index=True)
    ciphertext: Mapped[str] = mapped_column(Text, nullable=False)
    key_version: Mapped[str] = mapped_column(String(40), default="v1", nullable=False)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class MCPServer(Base, UUIDTimestampMixin):
    __tablename__ = "mcp_servers"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    transport: Mapped[str] = mapped_column(String(40), default="stdio", nullable=False)  # stdio|streamable_http
    endpoint_or_command: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class MCPTool(Base, UUIDTimestampMixin):
    __tablename__ = "mcp_tools"
    server_id: Mapped[str] = mapped_column(ForeignKey("mcp_servers.id", ondelete="CASCADE"), index=True)
    tool_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="core", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    input_schema: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    risk_class: Mapped[str] = mapped_column(String(40), default="READ", nullable=False)  # READ|DRAFT|WRITE|PUBLISH|DELETE
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Agent(Base, UUIDTimestampMixin):
    __tablename__ = "agents"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    template_type: Mapped[str] = mapped_column(String(80), default="custom", nullable=False)
    instructions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    provider: Mapped[str] = mapped_column(String(60), default="offline_mock", nullable=False)
    model: Mapped[str] = mapped_column(String(80), default="baddie-sim-v1", nullable=False)
    tool_allowlist: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    limits: Mapped[dict] = mapped_column(JSON, default=lambda: {"max_tool_calls": 10, "timeout_sec": 60}, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Workflow(Base, UUIDTimestampMixin):
    __tablename__ = "workflows"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    definition_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)


class WorkflowRun(Base, UUIDTimestampMixin):
    __tablename__ = "workflow_runs"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(40), default="queued", nullable=False, index=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(120), unique=True)
    correlation_id: Mapped[str] = mapped_column(String(36), default=new_uuid, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    error_message: Mapped[Optional[str]] = mapped_column(Text)


class WorkflowStep(Base, UUIDTimestampMixin):
    __tablename__ = "workflow_steps"
    run_id: Mapped[str] = mapped_column(ForeignKey("workflow_runs.id", ondelete="CASCADE"), index=True)
    node_id: Mapped[str] = mapped_column(String(120), nullable=False)
    node_type: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)
    input_ref: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    output_ref: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    error_code: Mapped[Optional[str]] = mapped_column(String(80))


class Approval(Base, UUIDTimestampMixin):
    __tablename__ = "approvals"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    run_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workflow_runs.id", ondelete="SET NULL"), index=True)
    requester_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    requesting_agent: Mapped[Optional[str]] = mapped_column(String(160))
    connector_key: Mapped[str] = mapped_column(String(80), nullable=False)
    target_account: Mapped[str] = mapped_column(String(200), default="default", nullable=False)
    action_type: Mapped[str] = mapped_column(String(80), nullable=False)
    requested_permission: Mapped[str] = mapped_column(String(40), default="PUBLISH", nullable=False)
    action_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    action_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    decision: Mapped[str] = mapped_column(String(40), default="pending", nullable=False, index=True)  # pending|approved|rejected|expired|used
    decided_by: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class APIKey(Base, UUIDTimestampMixin):
    __tablename__ = "api_keys"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(20), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    scopes: Mapped[list] = mapped_column(JSON, default=lambda: ["read", "mcp"], nullable=False)
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class Webhook(Base, UUIDTimestampMixin):
    __tablename__ = "webhooks"
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    endpoint: Mapped[str] = mapped_column(String(500), nullable=False)
    event_types: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    signing_secret_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)


class AuditLog(Base, UUIDTimestampMixin):
    __tablename__ = "audit_logs"
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="SET NULL"), index=True)
    actor: Mapped[str] = mapped_column(String(160), nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    target: Mapped[str] = mapped_column(String(255), nullable=False)
    result: Mapped[str] = mapped_column(String(40), nullable=False)
    correlation_id: Mapped[Optional[str]] = mapped_column(String(36))
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    __table_args__ = (Index("ix_audit_workspace_created", "workspace_id", "created_at"),)
