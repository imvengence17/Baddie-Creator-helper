# BADDIE — Google Antigravity Setup

1. Start the BADDIE backend (`uvicorn app.main:app --port 8000`) and register/login in the web dashboard (`http://localhost:5173`).
2. Open **MCP Manager** in the BADDIE sidebar and select **Google Antigravity** from the Configuration Generator.
3. Copy either the **Local `stdio`** or **Remote Streamable HTTP** configuration (no real secrets are ever embedded in exported templates).

### Example Remote Configuration (Antigravity)
```json
{
  "mcpServers": {
    "baddie": {
      "serverUrl": "https://YOUR_BADDIE_HOST/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_BADDIE_TOKEN"
      }
    }
  }
}
```

### Example Local `stdio` Configuration (Windows PowerShell)
```json
{
  "mcpServers": {
    "baddie": {
      "command": "C:\\VScode\\PROJECTS\\Mega Projects\\baddie\\backend\\.venv\\Scripts\\python.exe",
      "args": ["-m", "app.mcp.server"],
      "env": {
        "BADDIE_WORKSPACE_ID": "YOUR_WORKSPACE_ID"
      }
    }
  }
}
```
