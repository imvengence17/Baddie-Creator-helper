# BADDIE — MCP Setup Guide

BADDIE implements an official **Model Context Protocol (MCP)** server using the `mcp` Python SDK (`FastMCP`), supporting both:
- **Local `stdio` transport** (for local AI clients like Google Antigravity, Claude Desktop, Cursor)
- **Remote Streamable HTTP transport** (for hosted deployments over TLS + Bearer auth)

## Starting the BADDIE MCP Server (`stdio`)

From `backend/` (with your virtual environment activated):
```powershell
.\.venv\Scripts\python.exe -m app.mcp.server
```

## Available Tool Categories

- **Core (Read-only)**: `baddie_get_status`, `baddie_list_connections`, `baddie_list_integrations`, `baddie_get_connection_details`, `baddie_list_available_tools`
- **Workflows**: `baddie_list_workflows`, `baddie_get_workflow`, `baddie_create_workflow`, `baddie_run_workflow`, `baddie_get_workflow_status`
- **Developer**: `baddie_search_repositories`, `baddie_get_repository_details`, `baddie_create_issue`
- **Productivity**: `baddie_search_documents`, `baddie_create_document`, `baddie_search_spreadsheets`
- **Social**: `baddie_get_account_information`, `baddie_get_analytics`, `baddie_create_content_draft`, `baddie_publish_content`
- **Approvals**: `baddie_list_pending_approvals`, `baddie_get_approval_status`, `baddie_request_approval`

Every tool call validates input schemas, checks workspace & connector permissions, enforces approval policies, and writes an `AuditLog` entry.
