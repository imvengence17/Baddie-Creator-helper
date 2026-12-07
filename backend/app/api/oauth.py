"""Official OAuth 2.0 authorization & callback flows for YouTube, Instagram, Google, and GitHub."""

import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Dict, Any
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_workspace_member
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import encrypt_secret
from app.models import AuditLog, Connection, EncryptedSecret, Integration, User

oauth_router = APIRouter(prefix="/api/v1/oauth", tags=["oauth"])

# In-memory CSRF state store (TTL 10 minutes); use Redis in multi-worker production
_OAUTH_STATES: Dict[str, Dict[str, Any]] = {}


def _provider_oauth_config(provider: str) -> Dict[str, Any]:
    s = get_settings()
    redirect_uri = f"{s.BACKEND_URL}/api/v1/oauth/{provider}/callback"
    if provider == "youtube":
        return {
            "client_id": s.GOOGLE_CLIENT_ID,
            "client_secret": s.GOOGLE_CLIENT_SECRET,
            "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
            "token_url": "https://oauth2.googleapis.com/token",
            "scopes": "https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.upload",
            "redirect_uri": redirect_uri,
            "env_keys": ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"],
        }
    if provider in ("google_drive", "google_sheets", "gmail"):
        scope_map = {
            "google_drive": "https://www.googleapis.com/auth/drive.readonly",
            "google_sheets": "https://www.googleapis.com/auth/spreadsheets.readonly",
            "gmail": "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.compose",
        }
        return {
            "client_id": s.GOOGLE_CLIENT_ID,
            "client_secret": s.GOOGLE_CLIENT_SECRET,
            "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
            "token_url": "https://oauth2.googleapis.com/token",
            "scopes": scope_map[provider],
            "redirect_uri": redirect_uri,
            "env_keys": ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"],
        }
    if provider == "instagram":
        return {
            "client_id": s.META_APP_ID,
            "client_secret": s.META_APP_SECRET,
            "auth_url": "https://www.facebook.com/v21.0/dialog/oauth",
            "token_url": "https://graph.facebook.com/v21.0/oauth/access_token",
            "scopes": "instagram_basic,instagram_content_publish,pages_show_list",
            "redirect_uri": redirect_uri,
            "env_keys": ["META_APP_ID", "META_APP_SECRET"],
        }
    if provider == "github":
        return {
            "client_id": s.GITHUB_CLIENT_ID,
            "client_secret": s.GITHUB_CLIENT_SECRET,
            "auth_url": "https://github.com/login/oauth/authorize",
            "token_url": "https://github.com/login/oauth/access_token",
            "scopes": "repo read:user",
            "redirect_uri": redirect_uri,
            "env_keys": ["GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET"],
        }
    raise HTTPException(status_code=404, detail=f"OAuth is not configured for provider '{provider}'.")


@oauth_router.get("/{provider}/authorize")
async def oauth_authorize(
    provider: str,
    workspace_id: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db, allowed_roles=("owner", "admin", "builder"))
    cfg = _provider_oauth_config(provider)

    if not cfg["client_id"] or not cfg["client_secret"]:
        return {
            "configured": False,
            "provider": provider,
            "redirect_uri": cfg["redirect_uri"],
            "missing_env_keys": cfg["env_keys"],
            "message": f"Add {', '.join(cfg['env_keys'])} to backend/.env and register {cfg['redirect_uri']} in the provider's developer console to enable OAuth sign-in.",
        }

    state = secrets.token_urlsafe(24)
    _OAUTH_STATES[state] = {
        "provider": provider,
        "workspace_id": workspace_id,
        "user_id": current_user.id,
        "user_email": current_user.email,
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10),
    }

    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": cfg["redirect_uri"],
        "response_type": "code",
        "scope": cfg["scopes"],
        "state": state,
    }
    if provider in ("youtube", "google_drive", "google_sheets", "gmail"):
        params["access_type"] = "offline"
        params["prompt"] = "consent"

    return {
        "configured": True,
        "provider": provider,
        "authorization_url": f"{cfg['auth_url']}?{urlencode(params)}",
    }


@oauth_router.get("/{provider}/callback")
async def oauth_callback(
    provider: str,
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    st = _OAUTH_STATES.pop(state, None)
    if not st or st["provider"] != provider or st["expires_at"] < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state parameter.")

    cfg = _provider_oauth_config(provider)
    async with httpx.AsyncClient(timeout=15.0) as client:
        headers = {"Accept": "application/json"}
        resp = await client.post(
            cfg["token_url"],
            headers=headers,
            data={
                "client_id": cfg["client_id"],
                "client_secret": cfg["client_secret"],
                "code": code,
                "redirect_uri": cfg["redirect_uri"],
                "grant_type": "authorization_code",
            },
        )
        if resp.status_code != 200:
            return RedirectResponse(f"{settings.FRONTEND_URL}?oauth_error={provider}_token_exchange_failed")
        token_data = resp.json()

    integ = (await db.execute(select(Integration).where(Integration.provider_key == provider))).scalar_one_or_none()
    if not integ:
        return RedirectResponse(f"{settings.FRONTEND_URL}?oauth_error=unknown_integration")

    conn = Connection(
        workspace_id=st["workspace_id"],
        integration_id=integ.id,
        owner_id=st["user_id"],
        display_name=f"{integ.name} (OAuth Connected)",
        status="connected",
        is_simulated=False,
        granted_scopes=cfg["scopes"].replace(",", " ").split(),
        last_health_check=datetime.now(timezone.utc),
    )
    db.add(conn)
    await db.flush()
    db.add(EncryptedSecret(connection_id=conn.id, ciphertext=encrypt_secret(json.dumps(token_data))))
    db.add(
        AuditLog(
            workspace_id=st["workspace_id"],
            actor=st["user_email"],
            action="OAUTH_CONNECTED",
            target=provider,
            result="success",
        )
    )
    await db.commit()
    return RedirectResponse(f"{settings.FRONTEND_URL}?oauth_connected={provider}")
