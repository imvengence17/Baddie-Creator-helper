"""Client-specific MCP configuration generator & compatibility profiles (no real secrets exposed)."""

from typing import Any, Dict

CLIENT_PROFILES: Dict[str, Dict[str, Any]] = {
    "antigravity": {
        "display_name": "Google Antigravity",
        "supported_transports": ["stdio", "streamable_http"],
        "config_path": "~/.gemini/antigravity/mcp_config.json",
        "supports_resources": True,
        "supports_prompts": True,
        "notes": "Supports both local stdio and remote Streamable HTTP with Bearer token headers.",
    },
    "claude": {
        "display_name": "Claude Desktop",
        "supported_transports": ["stdio"],
        "config_path": "%APPDATA%\\Claude\\claude_desktop_config.json",
        "supports_resources": True,
        "supports_prompts": True,
        "notes": "Local stdio transport recommended for Claude Desktop.",
    },
    "cursor": {
        "display_name": "Cursor IDE",
        "supported_transports": ["stdio", "streamable_http"],
        "config_path": ".cursor/mcp.json",
        "supports_resources": True,
        "supports_prompts": False,
        "notes": "Supports tools and resources via workspace or global mcp.json.",
    },
    "gemini": {
        "display_name": "Gemini CLI",
        "supported_transports": ["stdio", "streamable_http"],
        "config_path": "~/.gemini/settings.json",
        "supports_resources": True,
        "supports_prompts": True,
        "notes": "Compatible with standard mcpServers JSON block.",
    },
}


def generate_mcp_config(client_type: str, transport: str = "streamable_http", workspace_id: str = "YOUR_WORKSPACE_ID") -> Dict[str, Any]:
    profile = CLIENT_PROFILES.get(client_type, CLIENT_PROFILES["antigravity"])
    if transport == "stdio":
        config = {
            "mcpServers": {
                "baddie": {
                    "command": "python",
                    "args": ["-m", "app.mcp.server"],
                    "env": {
                        "BADDIE_WORKSPACE_ID": workspace_id,
                        "BADDIE_API_KEY": "YOUR_BADDIE_API_KEY",
                    },
                }
            }
        }
    else:
        config = {
            "mcpServers": {
                "baddie": {
                    "serverUrl": "https://YOUR_BADDIE_HOST/mcp",
                    "headers": {
                        "Authorization": "Bearer YOUR_BADDIE_TOKEN",
                    },
                }
            }
        }
    return {"client_type": client_type, "profile": profile, "transport": transport, "config": config}
