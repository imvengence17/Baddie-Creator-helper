# BADDIE — Database Design

All tables use **UUID** primary keys, **UTC** timestamps (`created_at`, `updated_at`), foreign key constraints, and workspace-scoped indexes.

## Core Entities (17 Models)

| Table | Purpose |
| :--- | :--- |
| `users` | Authentication identity, password hash, role, theme preferences |
| `workspaces` | Tenant boundary for connections, MCP servers, workflows, agents |
| `workspace_members` | RBAC membership (`owner`, `admin`, `builder`, `operator`, `viewer`) |
| `ai_clients` | Client compatibility profiles (Antigravity, Claude, Cursor, Gemini) |
| `integrations` | Connector catalog definitions (GitHub, Drive, Sheets, Notion, Gmail, YouTube, Instagram, etc.) |
| `connections` | Workspace-scoped connector instances with status (`simulated`, `connected`, `disconnected`, etc.) |
| `encrypted_secrets` | Authenticated ciphertext (`Fernet`) + key version, isolated from connection metadata |
| `mcp_servers` | Registered local (`stdio`) or remote (`streamable_http`) MCP servers |
| `mcp_tools` | Discovered tools with description, JSON input schema, risk class, enabled flag |
| `agents` | Task-specific agents with model provider, explicit `tool_allowlist`, budgets |
| `workflows` | Versioned JSON DAG definitions (`nodes`, `edges`, `trigger`) |
| `workflow_runs` | Persistent execution state with `correlation_id` and `idempotency_key` |
| `workflow_steps` | Per-node execution state, inputs, outputs, retry count, error code |
| `approvals` | Single-use approval grants bound to `action_hash`, `requester_id`, `decision`, `expires_at` |
| `api_keys` | SHA-256 hashed workspace API keys with scopes and `last_used_at` |
| `webhooks` | Signed webhook endpoints, event subscriptions, delivery status |
| `audit_logs` | Immutable security & execution audit trail (`actor`, `action`, `target`, `result`, `correlation_id`) |
