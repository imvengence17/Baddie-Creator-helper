"""Authentication and Workspace management endpoints (/api/v1)."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_workspace_member
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models import AuditLog, MCPServer, MCPTool, User, Workspace, WorkspaceMember
from app.schemas.v1 import TokenResponse, UserLogin, UserRegister, UserResponse, WorkspaceCreate, WorkspaceResponse

auth_router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
workspaces_router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])


async def _seed_workspace_mcp(db: AsyncSession, workspace_id: str) -> None:
    """Register the built-in BADDIE MCP Server and its 22 catalog tools for a new workspace."""
    from app.mcp.catalog import BADDIE_TOOL_CATALOG

    srv = MCPServer(
        workspace_id=workspace_id,
        name="BADDIE Core MCP Server",
        transport="stdio",
        endpoint_or_command="python -m app.mcp.server",
        status="active",
        enabled=True,
    )
    db.add(srv)
    await db.flush()
    for t in BADDIE_TOOL_CATALOG:
        db.add(
            MCPTool(
                server_id=srv.id,
                tool_name=t["name"],
                category=t["category"],
                description=t["description"],
                input_schema=t["input_schema"],
                risk_class=t["risk_class"],
                enabled=True,
            )
        )


@auth_router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)):
    existing = (await db.execute(select(User).where(User.email == payload.email.lower()))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail={"code": "EMAIL_EXISTS", "message": "Email already registered."})

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    await db.flush()

    ws = Workspace(name=f"{user.full_name}'s Workspace", owner_id=user.id)
    db.add(ws)
    await db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
    await _seed_workspace_mcp(db, ws.id)
    db.add(AuditLog(workspace_id=ws.id, actor=user.email, action="USER_REGISTERED", target=user.id, result="success"))
    await db.commit()
    await db.refresh(user)
    return user


@auth_router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.email == payload.email.lower()))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail={"code": "INVALID_CREDENTIALS", "message": "Incorrect email or password."})
    token = create_access_token(user.id)
    db.add(AuditLog(actor=user.email, action="USER_LOGIN", target=user.id, result="success"))
    await db.commit()
    return TokenResponse(access_token=token)


@auth_router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    return {"status": "ok"}


@auth_router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    return current_user


@auth_router.patch("/preferences")
async def update_preferences(
    prefs: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    current_user.preferences = {**current_user.preferences, **prefs}
    await db.commit()
    await db.refresh(current_user)
    return current_user


@workspaces_router.get("", response_model=List[WorkspaceResponse])
async def list_workspaces(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(Workspace)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == current_user.id, WorkspaceMember.status == "active")
        .order_by(Workspace.created_at.desc())
    )
    return list(res.scalars().all())


@workspaces_router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws = Workspace(name=payload.name.strip(), owner_id=current_user.id)
    db.add(ws)
    await db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=current_user.id, role="owner"))
    await _seed_workspace_mcp(db, ws.id)
    db.add(AuditLog(workspace_id=ws.id, actor=current_user.email, action="WORKSPACE_CREATED", target=ws.id, result="success"))
    await db.commit()
    await db.refresh(ws)
    return ws


@workspaces_router.get("/{workspace_id}/members")
async def list_members(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    res = await db.execute(
        select(WorkspaceMember, User.email, User.full_name)
        .join(User, User.id == WorkspaceMember.user_id)
        .where(WorkspaceMember.workspace_id == workspace_id)
    )
    return [
        {"id": m.id, "user_id": m.user_id, "email": email, "full_name": name, "role": m.role, "status": m.status}
        for m, email, name in res.all()
    ]
