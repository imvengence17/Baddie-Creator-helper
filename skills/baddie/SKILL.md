---
name: baddie
description: >-
  Connects AI coding agents to BADDIE's Universal AI Integration, MCP Management,
  and Workflow Automation platform. Use when inspecting integrations, running
  authorized MCP tools, managing workflows, or checking pending approvals.
---

# BADDIE — Universal AI Integration & MCP Skill

Use this skill when working with **BADDIE** (`https://github.com/imvengence17/Baddie-Creator-helper`).

## Available MCP Tools

- **Core (Read-Only)**: `baddie_get_status`, `baddie_list_connections`, `baddie_list_integrations`, `baddie_get_connection_details`, `baddie_list_available_tools`
- **Workflows**: `baddie_list_workflows`, `baddie_get_workflow`, `baddie_create_workflow`, `baddie_run_workflow`, `baddie_get_workflow_status`
- **Developer (GitHub)**: `baddie_search_repositories`, `baddie_get_repository_details`, `baddie_create_issue`
- **Productivity (Drive / Sheets / Notion)**: `baddie_search_documents`, `baddie_create_document`, `baddie_search_spreadsheets`
- **Social (YouTube / Instagram)**: `baddie_get_account_information`, `baddie_get_analytics`, `baddie_create_content_draft`, `baddie_publish_content`
- **Approvals**: `baddie_list_pending_approvals`, `baddie_get_approval_status`, `baddie_request_approval`

## Standard Workflow

1. Call `baddie_get_status` and `baddie_list_integrations` to verify server health and available connectors.
2. Execute read-only or draft tools directly when permitted.
3. For any `WRITE`, `PUBLISH`, or `DELETE` operation, submit an approval request and direct the user to the BADDIE **Approvals** dashboard (`http://localhost:5173`).
