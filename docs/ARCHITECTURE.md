# BADDIE — System Architecture

> **"One AI. Every Platform. Endless Possibilities."**

## 1. Overview

BADDIE is a universal AI integration, MCP management, and automation platform. It operates in two synchronized modes:
1. **Centralized Web Dashboard** (React, TypeScript, Vite, Tailwind CSS, TanStack Query, React Flow)
2. **Direct AI-Client Integration via MCP** (Official MCP Python SDK supporting `stdio` and Streamable HTTP transports)

## 2. Layered Architecture

```
+-------------------------------------------------------------------+
|                     USER / AI CLIENT LAYER                        |
|  [BADDIE Web App (React)]        [Antigravity / Claude / Cursor]  |
+--------------+------------------------------------+---------------+
               | REST (/api/v1)                     | MCP (stdio/HTTP)
+--------------v------------------------------------v---------------+
|                     FASTAPI + MCP SERVER                          |
|  Auth / Workspaces / Connectors / Workflows / Agents / Approvals  |
+----------------------------------+--------------------------------+
                                   |
+----------------------------------v--------------------------------+
|               AUTHORIZATION, POLICY & AUDIT LAYER                 |
|  RBAC · Workspace Isolation · Scopes · Payload-Hash Approvals     |
+----------------------------------+--------------------------------+
                                   |
        +--------------------------+--------------------------+
        |                          |                          |
+-------v-------+          +-------v-------+          +-------v-------+
|  CONNECTOR    |          |  WORKFLOW     |          |  AGENT        |
|  REGISTRY     |          |  DAG ENGINE   |          |  RUNTIME      |
+-------+-------+          +-------+-------+          +-------+-------+
        |                          |                          |
+-------v--------------------------v--------------------------v-------+
|        PostgreSQL (SQLAlchemy + Alembic) | Redis | EncryptedSecrets |
+---------------------------------------------------------------------+
```

## 3. Core Invariants

1. **MCP-First, Not MCP-Only**: MCP is the primary AI-facing protocol; `/api/v1` REST endpoints and signed webhooks support the web dashboard and OAuth flows.
2. **Honest Integration Status**: `simulated`, `configured`, `connected`, `degraded`, and `disconnected` states are strictly separated. Simulated adapters are never labeled live.
3. **Approval-Gated Consequential Actions**: `PUBLISH`, `WRITE`, and `DELETE` actions require an active `Approval` bound to a specific `action_hash` (canonicalized payload SHA-256), with self-approval blocked and re-verification enforced at execution time.
4. **Secret Protection**: OAuth tokens and API secrets are encrypted at rest via `Fernet` (`EncryptedSecret`) and never stored in plaintext or returned in API responses, logs, or exported MCP configs.
