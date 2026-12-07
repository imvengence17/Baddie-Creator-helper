# BADDIE Plugin Rules

1. **Approval-Gated External Writes**: Never bypass BADDIE's Approval Centre for `WRITE`, `PUBLISH`, or `DELETE` MCP tools (`baddie_create_issue`, `baddie_create_document`, `baddie_publish_content`). Always request approval via `baddie_request_approval` and wait for human authorization.
2. **Honest Integration Status**: Never claim a `simulated` connector is connected to a live provider.
3. **Secret Hygiene**: Never log, print, or commit `.env` files, API keys, or OAuth tokens.
4. **Workspace Isolation**: Always pass the active `workspace_id` and respect per-agent `tool_allowlist` boundaries.
