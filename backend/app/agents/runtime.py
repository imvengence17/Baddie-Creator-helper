"""Agent Runtime with explicit tool allowlists, offline mock mode, and audit traces."""

from typing import Any, Dict, List
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.mcp.executor import MCPExecutionError, execute_mcp_tool
from app.models import Agent, AuditLog, User

AGENT_TEMPLATES: List[Dict[str, Any]] = [
    {"template_type": "social_media", "name": "Social Media Agent", "instructions": "Draft social posts and check analytics; publishing requires approval.", "tool_allowlist": ["baddie_get_account_information", "baddie_get_analytics", "baddie_create_content_draft"]},
    {"template_type": "developer", "name": "Developer Agent", "instructions": "Search repositories and inspect code details.", "tool_allowlist": ["baddie_search_repositories", "baddie_get_repository_details"]},
    {"template_type": "research", "name": "Research Agent", "instructions": "Inspect workspace status, connections, and documents.", "tool_allowlist": ["baddie_get_status", "baddie_list_connections", "baddie_search_documents"]},
    {"template_type": "productivity", "name": "Productivity Agent", "instructions": "Search documents and spreadsheets.", "tool_allowlist": ["baddie_search_documents", "baddie_search_spreadsheets"]},
    {"template_type": "business_reporting", "name": "Business Reporting Agent", "instructions": "Summarize workflows and pending approvals.", "tool_allowlist": ["baddie_list_workflows", "baddie_list_pending_approvals"]},
]


async def run_agent(
    db: AsyncSession,
    agent: Agent,
    user: User,
    prompt: str,
) -> Dict[str, Any]:
    """Execute an agent within its explicit tool allowlist and workspace scope."""
    if not agent.enabled:
        return {"status": "disabled", "message": "Agent is currently disabled."}

    settings = get_settings()
    mode = "offline_mock" if not (settings.OPENAI_API_KEY or settings.GEMINI_API_KEY) else agent.provider

    tool_trace: List[Dict[str, Any]] = []
    if agent.tool_allowlist:
        first_tool = agent.tool_allowlist[0]
        try:
            res = await execute_mcp_tool(
                db=db,
                user=user,
                workspace_id=agent.workspace_id,
                tool_name=first_tool,
                arguments={"workspace_id": agent.workspace_id, "query": prompt[:60]},
                allowed_tools=agent.tool_allowlist,
            )
            tool_trace.append({"tool": first_tool, "status": "ok", "output": res["result"]})
        except MCPExecutionError as exc:
            tool_trace.append({"tool": first_tool, "status": "blocked", "code": exc.code, "message": exc.message})

    db.add(AuditLog(workspace_id=agent.workspace_id, actor=f"agent:{agent.name}", action="AGENT_EXECUTED", target=agent.id, result="success"))
    await db.commit()

    return {
        "agent_id": agent.id,
        "agent_name": agent.name,
        "execution_mode": mode,
        "prompt": prompt,
        "tool_allowlist": agent.tool_allowlist,
        "tool_trace": tool_trace,
        "response": f"[{mode}] Agent '{agent.name}' processed prompt with {len(agent.tool_allowlist)} permitted tool(s).",
    }
