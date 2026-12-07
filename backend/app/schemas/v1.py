"""Pydantic v1 request and response schemas for BADDIE."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    status: str
    preferences: Dict[str, Any]
    created_at: datetime
    model_config = {"from_attributes": True}


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)


class WorkspaceResponse(BaseModel):
    id: str
    name: str
    owner_id: str
    settings: Dict[str, Any]
    created_at: datetime
    model_config = {"from_attributes": True}


class ConnectionCreate(BaseModel):
    workspace_id: str
    provider_key: str
    display_name: Optional[str] = None
    credentials: Dict[str, Any] = Field(default_factory=dict)
    use_simulated: bool = False


class MCPServerCreate(BaseModel):
    workspace_id: str
    name: str = Field(min_length=1, max_length=160)
    transport: str = Field(default="stdio", pattern="^(stdio|streamable_http)$")
    endpoint_or_command: str = Field(min_length=1, max_length=500)


class MCPToolCallRequest(BaseModel):
    workspace_id: str
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    approval_id: Optional[str] = None


class WorkflowCreate(BaseModel):
    workspace_id: str
    name: str = Field(min_length=1, max_length=160)
    description: str = ""
    definition_json: Dict[str, Any]


class WorkflowRunRequest(BaseModel):
    idempotency_key: Optional[str] = None


class AgentCreate(BaseModel):
    workspace_id: str
    name: str = Field(min_length=1, max_length=160)
    template_type: str = "custom"
    instructions: str = ""
    provider: str = "offline_mock"
    model: str = "baddie-sim-v1"
    tool_allowlist: List[str] = Field(default_factory=list)


class AgentExecuteRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    reason: str = ""


class APIKeyCreate(BaseModel):
    workspace_id: str
    name: str = Field(min_length=1, max_length=120)
    scopes: List[str] = Field(default_factory=lambda: ["read", "mcp"])


class WebhookCreate(BaseModel):
    workspace_id: str
    endpoint: str = Field(min_length=8, max_length=500)
    event_types: List[str] = Field(default_factory=lambda: ["workflow.completed", "approval.requested"])
