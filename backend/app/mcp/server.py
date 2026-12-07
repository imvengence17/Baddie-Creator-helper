"""Official MCP Python SDK Server for BADDIE (supports stdio and Streamable HTTP)."""

import os
from mcp.server.mcpserver import MCPServer

from app.integrations.registry import CONNECTOR_REGISTRY
from app.mcp.catalog import BADDIE_TOOL_CATALOG

mcp = MCPServer("BADDIE")


@mcp.tool()
def baddie_get_status(workspace_id: str = "default") -> dict:
    """Return BADDIE MCP server status and registered connector count."""
    return {
        "service": "BADDIE MCP Server",
        "status": "healthy",
        "workspace_id": workspace_id,
        "registered_connectors": len(CONNECTOR_REGISTRY),
        "available_tools": len(BADDIE_TOOL_CATALOG),
    }


@mcp.tool()
def baddie_list_integrations() -> list[dict]:
    """List all supported BADDIE integration connectors and their capabilities."""
    return [
        {
            "provider_key": c.get_metadata().provider_key,
            "name": c.get_metadata().name,
            "category": c.get_metadata().category,
            "capabilities": c.get_capabilities(),
        }
        for c in CONNECTOR_REGISTRY.values()
    ]


@mcp.tool()
def baddie_list_available_tools() -> list[dict]:
    """List the BADDIE MCP tool catalog with risk classes."""
    return [
        {"name": t["name"], "category": t["category"], "risk_class": t["risk_class"], "description": t["description"]}
        for t in BADDIE_TOOL_CATALOG
    ]


@mcp.resource("baddie://catalog/integrations")
def integrations_resource() -> str:
    """Read-only resource listing supported BADDIE connectors."""
    lines = [f"- {c.get_metadata().provider_key}: {c.get_metadata().description}" for c in CONNECTOR_REGISTRY.values()]
    return "\n".join(lines)


@mcp.prompt()
def weekly_summary_prompt(workspace_name: str = "My Workspace") -> str:
    """Reusable prompt template for summarizing workspace activity."""
    return f"Review recent BADDIE executions, pending approvals, and integration health for {workspace_name}."


if __name__ == "__main__":
    transport = os.environ.get("BADDIE_MCP_TRANSPORT", "stdio")
    mcp.run(transport=transport)
