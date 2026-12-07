"""Comprehensive security, MCP, connector, workflow, and approval tests for BADDIE."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_baddie_v1.db"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.database import Base, engine
from app.main import app
from app.mcp.server import mcp as fastmcp_server


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.mark.asyncio
async def test_baddie_security_mcp_workflow_and_approvals():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Unauthenticated user cannot access private resources
        unauth = await client.get("/api/v1/workspaces")
        assert unauth.status_code == 401

        # Register & Login User A
        r_a = await client.post("/api/v1/auth/register", json={"email": "alice@baddie.dev", "full_name": "Alice", "password": "password123"})
        assert r_a.status_code == 201
        tok_a = (await client.post("/api/v1/auth/login", json={"email": "alice@baddie.dev", "password": "password123"})).json()["access_token"]
        h_a = {"Authorization": f"Bearer {tok_a}"}

        ws_a = (await client.get("/api/v1/workspaces", headers=h_a)).json()[0]["id"]

        # Register & Login User B
        await client.post("/api/v1/auth/register", json={"email": "bob@baddie.dev", "full_name": "Bob", "password": "password123"})
        tok_b = (await client.post("/api/v1/auth/login", json={"email": "bob@baddie.dev", "password": "password123"})).json()["access_token"]
        h_b = {"Authorization": f"Bearer {tok_b}"}

        # 2. Cross-tenant isolation: Bob cannot read Alice's workspace connections
        cross = await client.get(f"/api/v1/connections?workspace_id={ws_a}", headers=h_b)
        assert cross.status_code == 404

        # 3. Disconnected connector cannot execute MCP tool
        disc = await client.post("/api/v1/mcp/tools/call", headers=h_a, json={"workspace_id": ws_a, "tool_name": "baddie_search_repositories", "arguments": {"query": "mcp"}})
        assert disc.status_code == 409

        # Connect GitHub in simulated mode & test read-only MCP tool
        conn_res = await client.post("/api/v1/connections", headers=h_a, json={"workspace_id": ws_a, "provider_key": "github", "use_simulated": True, "credentials": {"access_token": "secret-tok"}})
        assert conn_res.status_code == 201
        assert "secret-tok" not in conn_res.text  # Secrets never appear in API responses

        ok_call = await client.post("/api/v1/mcp/tools/call", headers=h_a, json={"workspace_id": ws_a, "tool_name": "baddie_search_repositories", "arguments": {"query": "mcp"}})
        assert ok_call.status_code == 200
        assert ok_call.json()["result"]["simulated"] is True

        # 4. Restricted tool cannot bypass approval
        blocked = await client.post("/api/v1/mcp/tools/call", headers=h_a, json={"workspace_id": ws_a, "tool_name": "baddie_create_issue", "arguments": {"repo": "baddie/core", "title": "Test"}})
        assert blocked.status_code == 403
        approval_id = blocked.json()["detail"]["approval_id"]

        # 5. Rejected approval cannot be executed
        rej = await client.post(f"/api/v1/approvals/{approval_id}/decision", headers=h_a, json={"decision": "rejected", "reason": "No"})
        assert rej.status_code == 200
        retry_rej = await client.post("/api/v1/mcp/tools/call", headers=h_a, json={"workspace_id": ws_a, "tool_name": "baddie_create_issue", "arguments": {"repo": "baddie/core", "title": "Test"}, "approval_id": approval_id})
        assert retry_rej.status_code == 403

        # 6. Agent allowlist enforcement
        agent_res = await client.post("/api/v1/agents", headers=h_a, json={"workspace_id": ws_a, "name": "Reader", "tool_allowlist": ["baddie_get_status"]})
        assert agent_res.status_code == 201
        exec_res = await client.post(f"/api/v1/agents/{agent_res.json()['id']}/execute", headers=h_a, json={"prompt": "status"})
        assert exec_res.status_code == 200
        assert exec_res.json()["tool_trace"][0]["status"] == "ok"

        # 7. Workflow idempotency + SSRF error recording
        wf_ok = await client.post("/api/v1/workflows", headers=h_a, json={"workspace_id": ws_a, "name": "Simple", "definition_json": {"nodes": [{"id": "t", "type": "trigger.manual"}, {"id": "a", "type": "ai.summarize"}], "edges": [{"from": "t", "to": "a"}]}})
        assert wf_ok.status_code == 201
        wf_id = wf_ok.json()["id"]
        run1 = (await client.post(f"/api/v1/workflows/{wf_id}/run", headers=h_a, json={"idempotency_key": "idem-1"})).json()["run"]
        run2 = (await client.post(f"/api/v1/workflows/{wf_id}/run", headers=h_a, json={"idempotency_key": "idem-1"})).json()["run"]
        assert run1["id"] == run2["id"]

        wf_ssrf = await client.post("/api/v1/workflows", headers=h_a, json={"workspace_id": ws_a, "name": "SSRF Test", "definition_json": {"nodes": [{"id": "h", "type": "action.api_request", "config": {"url": "http://127.0.0.1:8000/secret"}}], "edges": []}})
        run_ssrf = (await client.post(f"/api/v1/workflows/{wf_ssrf.json()['id']}/run", headers=h_a, json={})).json()["run"]
        assert run_ssrf["status"] == "failed"
        assert "SSRF" in run_ssrf["error_message"]

        # 8. Antigravity MCP config export contains no real secrets
        cfg = (await client.get(f"/api/v1/mcp/config/antigravity?workspace_id={ws_a}", headers=h_a)).json()
        assert "YOUR_BADDIE_TOKEN" in str(cfg["config"])

        # 9. Official FastMCP server exposes tools
        tools = await fastmcp_server.list_tools()
        assert any(t.name == "baddie_get_status" for t in tools)

        # 10. OAuth authorize reports missing config honestly & simulated social connections cannot publish
        oauth_info = (await client.get(f"/api/v1/oauth/instagram/authorize?workspace_id={ws_a}", headers=h_a)).json()
        assert oauth_info["configured"] is False
        assert "META_APP_ID" in oauth_info["missing_env_keys"]

        ig_sim = await client.post("/api/v1/connections", headers=h_a, json={"workspace_id": ws_a, "provider_key": "instagram", "use_simulated": True})
        assert ig_sim.status_code == 201
        pub_sim = await client.post("/api/v1/mcp/tools/call", headers=h_a, json={"workspace_id": ws_a, "tool_name": "baddie_publish_content", "arguments": {"title": "Reel", "platform": "instagram"}})
        assert pub_sim.status_code == 403
        assert pub_sim.json()["detail"]["code"] == "SIMULATED_CANNOT_PUBLISH"
