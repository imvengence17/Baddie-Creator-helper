# BADDIE — Universal AI Integration, MCP Management & Automation Platform

> **"One AI. Every Platform. Endless Possibilities."**

**BADDIE** is an open-source, MCP-first AI integration and automation platform + reusable **Antigravity Plugin** (`plugin.json`, `mcp_config.json`, `rules/`, `skills/`). It bridges AI coding agents (**Google Antigravity**, **Claude**, **Cursor**, **Gemini CLI**) with external applications (GitHub, Google Drive, Google Sheets, Notion, Gmail, YouTube, Instagram, Slack) through a unified **Model Context Protocol (MCP)** server, a **React + React Flow** workflow studio, and an **approval-gated** security layer.

---

## Core Features

- **Official MCP Server (`stdio` & Streamable HTTP)**: Powered by the official `mcp` Python SDK (`MCPServer`), exposing 23 categorized tools, read-only resources, and reusable prompts.
- **Modular Connector Registry**: 13 built-in connectors (`baddie_internal`, `github`, `google_drive`, `google_sheets`, `notion`, `gmail`, `youtube`, `instagram`, `slack`, `antigravity`, `claude`, `cursor`, `local_files`) with explicit `simulated` vs `connected` status.
- **Visual Workflow Studio**: Drag-and-drop DAG builder (`@xyflow/react`) backed by a cycle-checked JSON DAG engine with SSRF protection, idempotency keys, and `approval.required` pauses.
- **Agent Hub**: Task-specific agents with starter templates, offline/mock mode, and strict per-agent `tool_allowlist` enforcement.
- **Approval Centre & Security**: Single-use payload-hashed approvals for `WRITE`, `PUBLISH`, and `DELETE` actions; Fernet secret encryption at rest; SHA-256 hashed API keys; workspace RBAC; and audit logging.

---

## Step 1: Install & Run BADDIE Locally (Windows PowerShell)

### 1. Clone the Repository
```powershell
git clone https://github.com/imvengence17/Baddie-Creator-helper.git
cd Baddie-Creator-helper
Copy-Item .env.example .env
```
*(Never commit `.env` — it is ignored by `.gitignore`.)*

### 2. Set Up & Start the Backend (FastAPI + MCP)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
- Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

### 3. Set Up & Start the Frontend (React + Vite)
Open a second PowerShell terminal:
```powershell
cd frontend
npm install
npm run dev
```
- Web Dashboard: `http://localhost:5173`

### Optional: Run Full Stack with Docker Compose (PostgreSQL + Redis)
```powershell
docker compose up --build
```

---

## Step 2: Connect BADDIE MCP to Your Coding Agent

Replace `<PATH_TO_BADDIE>` with the folder where you cloned this repo (for example, `C:\\Users\\YourName\\Baddie-Creator-helper`).

### 1. Google Antigravity

**Option A — Install as an Antigravity Plugin (Recommended):**
```powershell
agy plugin install https://github.com/imvengence17/Baddie-Creator-helper.git
```
This automatically loads `plugin.json`, `skills/baddie/SKILL.md`, `rules/AGENTS.md`, and `mcp_config.json`.

**Option B — Manual MCP Config (`C:\Users\<YourUsername>\.gemini\antigravity\mcp_config.json`):**
```json
{
  "mcpServers": {
    "baddie": {
      "command": "<PATH_TO_BADDIE>\\backend\\.venv\\Scripts\\python.exe",
      "args": ["-m", "app.mcp.server"],
      "cwd": "<PATH_TO_BADDIE>\\backend",
      "env": {
        "PYTHONPATH": "<PATH_TO_BADDIE>\\backend",
        "BADDIE_MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```
Restart or reload Antigravity after saving.

---

### 2. Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json` (on macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "baddie": {
      "command": "<PATH_TO_BADDIE>\\backend\\.venv\\Scripts\\python.exe",
      "args": ["-m", "app.mcp.server"],
      "cwd": "<PATH_TO_BADDIE>\\backend",
      "env": {
        "PYTHONPATH": "<PATH_TO_BADDIE>\\backend",
        "BADDIE_MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```
Restart Claude Desktop.

---

### 3. Claude Code (CLI)

Run this command in your terminal (after creating `backend\.venv`):
```powershell
claude mcp add baddie -- "<PATH_TO_BADDIE>\backend\.venv\Scripts\python.exe" -m app.mcp.server
```
Verify with `claude mcp list`.

---

### 4. Cursor IDE

Add to `.cursor/mcp.json` (project-level) or `C:\Users\<YourUsername>\.cursor\mcp.json` (global):
```json
{
  "mcpServers": {
    "baddie": {
      "command": "<PATH_TO_BADDIE>\\backend\\.venv\\Scripts\\python.exe",
      "args": ["-m", "app.mcp.server"],
      "cwd": "<PATH_TO_BADDIE>\\backend",
      "env": {
        "PYTHONPATH": "<PATH_TO_BADDIE>\\backend",
        "BADDIE_MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```
Reload Cursor MCP servers from **Settings → MCP**.

---

### 5. Gemini CLI

Edit `C:\Users\<YourUsername>\.gemini\settings.json`:
```json
{
  "mcpServers": {
    "baddie": {
      "command": "<PATH_TO_BADDIE>\\backend\\.venv\\Scripts\\python.exe",
      "args": ["-m", "app.mcp.server"],
      "cwd": "<PATH_TO_BADDIE>\\backend",
      "env": {
        "PYTHONPATH": "<PATH_TO_BADDIE>\\backend",
        "BADDIE_MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```

---

### 6. Remote / Other MCP Clients (Streamable HTTP)

If you host BADDIE on a remote server, generate a workspace API key in **API & Webhooks** on the dashboard and use:
```json
{
  "mcpServers": {
    "baddie": {
      "serverUrl": "https://YOUR_BADDIE_HOST/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_BADDIE_API_KEY"
      }
    }
  }
}
```

---

## Step 3: Verify MCP Tools & Tests

Once connected in any coding agent, ask:
> *"Check `baddie_get_status` and list the available BADDIE integrations."*

### Run Automated Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v ..\tests\security\test_baddie_platform.py
```

### Build Frontend
```powershell
cd frontend
npm run build
```

---

## Documentation

- [Complete Connections & OAuth Guide](docs/CONNECTIONS_GUIDE.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Database Model (17 Entities)](docs/DATABASE.md)
- [MCP Setup Guide](docs/MCP_SETUP.md)
- [Google Antigravity Setup](docs/ANTIGRAVITY_SETUP.md)
- [Connector Development Guide](docs/CONNECTOR_DEVELOPMENT.md)
- [REST API Reference (`/api/v1`)](docs/API_REFERENCE.md)
- [Security Architecture](docs/SECURITY.md)
- [Workflow DAG Engine](docs/WORKFLOW_ENGINE.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Development Roadmap](docs/ROADMAP.md)
