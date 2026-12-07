# BADDIE — API Reference (`/api/v1`)

Interactive OpenAPI documentation is available at `http://localhost:8000/docs` when the backend is running.

- **Auth**: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`
- **Workspaces**: `GET /api/v1/workspaces`, `POST /api/v1/workspaces`
- **Dashboard**: `GET /api/v1/dashboard?workspace_id=...`
- **Integrations & Connections**: `GET /api/v1/integrations`, `GET /api/v1/connections`, `POST /api/v1/connections`, `POST /api/v1/connections/{id}/test`, `DELETE /api/v1/connections/{id}`
- **MCP Manager**: `GET/POST /api/v1/mcp/servers`, `DELETE /api/v1/mcp/servers/{id}`, `POST /api/v1/mcp/servers/{id}/test`, `GET /api/v1/mcp/tools`, `GET /api/v1/mcp/config/{client_type}`
- **Workflows**: `GET/POST /api/v1/workflows`, `POST /api/v1/workflows/{id}/validate`, `POST /api/v1/workflows/{id}/run`, `GET /api/v1/workflow-runs`, `POST /api/v1/workflow-runs/{id}/cancel`
- **Agents**: `GET/POST/PATCH /api/v1/agents`, `POST /api/v1/agents/{id}/execute`
- **Approvals**: `GET /api/v1/approvals`, `POST /api/v1/approvals/{id}/decision`
- **API Keys & Webhooks**: `GET/POST/DELETE /api/v1/api-keys`, `GET/POST/DELETE /api/v1/webhooks`
- **Monitoring**: `GET /api/v1/monitoring/health`, `GET /api/v1/audit-logs`
