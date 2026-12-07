"""Approval Centre, API Keys, Webhooks, Monitoring, and Audit Logs (/api/v1)."""

from datetime import datetime, timezone
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_workspace_member
from app.core.database import get_db
from app.core.security import generate_api_key, validate_outbound_url
from app.models import APIKey, Approval, AuditLog, User, Webhook, WorkflowRun
from app.schemas.v1 import APIKeyCreate, ApprovalDecisionRequest, WebhookCreate

approvals_router = APIRouter(prefix="/api/v1/approvals", tags=["approvals"])
keys_router = APIRouter(prefix="/api/v1/api-keys", tags=["api-keys"])
webhooks_router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])
monitoring_router = APIRouter(prefix="/api/v1", tags=["monitoring"])


@approvals_router.get("")
async def list_approvals(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    return list((await db.execute(select(Approval).where(Approval.workspace_id == workspace_id).order_by(Approval.created_at.desc()))).scalars().all())


@approvals_router.post("/{approval_id}/decision")
async def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    appr = (await db.execute(select(Approval).where(Approval.id == approval_id))).scalar_one_or_none()
    if not appr:
        raise HTTPException(status_code=404, detail="Approval request not found.")
    await require_workspace_member(appr.workspace_id, current_user, db, allowed_roles=("owner", "admin", "operator"))

    if appr.decision != "pending":
        raise HTTPException(status_code=409, detail=f"Approval already resolved as '{appr.decision}'.")
    exp = appr.expires_at.replace(tzinfo=timezone.utc) if appr.expires_at.tzinfo is None else appr.expires_at
    if exp < datetime.now(timezone.utc):
        appr.decision = "expired"
        await db.commit()
        raise HTTPException(status_code=409, detail="Approval request has expired.")

    appr.decision = payload.decision
    appr.decided_by = current_user.id
    appr.reason = payload.reason

    # If linked to a paused workflow run, update run status accordingly
    if appr.run_id:
        run = (await db.execute(select(WorkflowRun).where(WorkflowRun.id == appr.run_id))).scalar_one_or_none()
        if run and run.status == "waiting_approval":
            run.status = "succeeded" if payload.decision == "approved" else "rejected"
            run.finished_at = datetime.now(timezone.utc)

    db.add(AuditLog(workspace_id=appr.workspace_id, actor=current_user.email, action=f"APPROVAL_{payload.decision.upper()}", target=appr.id, result=payload.decision))
    await db.commit()
    await db.refresh(appr)
    return appr


@keys_router.get("")
async def list_api_keys(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    return list((await db.execute(select(APIKey).where(APIKey.workspace_id == workspace_id, APIKey.revoked_at.is_(None)))).scalars().all())


@keys_router.post("", status_code=status.HTTP_201_CREATED)
async def create_api_key(
    payload: APIKeyCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(payload.workspace_id, current_user, db, allowed_roles=("owner", "admin"))
    raw, key_hash = generate_api_key()
    key = APIKey(workspace_id=payload.workspace_id, name=payload.name, key_prefix=raw[:14], key_hash=key_hash, scopes=payload.scopes)
    db.add(key)
    db.add(AuditLog(workspace_id=payload.workspace_id, actor=current_user.email, action="API_KEY_CREATED", target=key.key_prefix, result="success"))
    await db.commit()
    await db.refresh(key)
    return {"api_key": key, "plaintext_key_once": raw}


@keys_router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    key = (await db.execute(select(APIKey).where(APIKey.id == key_id))).scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=404, detail="API key not found.")
    await require_workspace_member(key.workspace_id, current_user, db, allowed_roles=("owner", "admin"))
    key.revoked_at = datetime.now(timezone.utc)
    await db.commit()


@webhooks_router.get("")
async def list_webhooks(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    return list((await db.execute(select(Webhook).where(Webhook.workspace_id == workspace_id))).scalars().all())


@webhooks_router.post("", status_code=status.HTTP_201_CREATED)
async def create_webhook(
    payload: WebhookCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(payload.workspace_id, current_user, db, allowed_roles=("owner", "admin"))
    if not validate_outbound_url(payload.endpoint):
        raise HTTPException(status_code=400, detail="Webhook URL failed SSRF validation (public http/https required).")
    wh = Webhook(
        workspace_id=payload.workspace_id,
        endpoint=payload.endpoint,
        event_types=payload.event_types,
        signing_secret_ref=f"whsec_{secrets.token_hex(12)}",
    )
    db.add(wh)
    await db.commit()
    await db.refresh(wh)
    return wh


@webhooks_router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook(
    webhook_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    wh = (await db.execute(select(Webhook).where(Webhook.id == webhook_id))).scalar_one_or_none()
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook not found.")
    await require_workspace_member(wh.workspace_id, current_user, db, allowed_roles=("owner", "admin"))
    await db.delete(wh)
    await db.commit()


@monitoring_router.get("/monitoring/health")
async def monitoring_health():
    return {
        "api": "healthy",
        "database": "connected",
        "mcp_server": "ready",
        "worker": "inline_ready",
    }


@monitoring_router.get("/audit-logs")
async def list_audit_logs(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    return list((await db.execute(select(AuditLog).where(AuditLog.workspace_id == workspace_id).order_by(AuditLog.created_at.desc()).limit(100))).scalars().all())
