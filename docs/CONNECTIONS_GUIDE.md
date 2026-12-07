# BADDIE — Complete Connections & Integration Guide

This guide explains **every connection type** in BADDIE and how to connect each one in the **Connect** page (`http://localhost:5173` → **Connect**).

---

## How Connecting Works in the Web App

1. Open **Connect** in the left sidebar (`MAIN → Connect`).
2. Search or filter by category (`ai`, `developer`, `productivity`, `social`, `communication`, `storage`).
3. Click **Connect** on any card. Depending on the connector, you have up to 3 options:
   - **Quick Connect (No Developer App Needed)**: Enter your `@username` / channel handle and click **Link Account** for local workflows, niche planning, and drafts (runs in `simulated` mode; live publishing is blocked).
   - **Official OAuth 2.0 Sign-In**: Click **Continue with {Provider}** to sign in via Google, Meta, or GitHub.
   - **Paste API Key / Access Token**: Paste your personal API key or token; BADDIE encrypts it at rest with `Fernet` (`EncryptedSecret`) and never exposes it in logs or API responses.

---

## 1. AI & Research Connectors (API Keys)

| Connector | Where to Get Key | How to Connect in Web App |
| :--- | :--- | :--- |
| **OpenAI** | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | **Connect → OpenAI** → paste `sk-...` key → **Save Key** (or set `OPENAI_API_KEY` in `backend/.env`). |
| **Google Gemini** | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | **Connect → Google Gemini** → paste `AIza...` key → **Save Key** (or set `GEMINI_API_KEY` in `backend/.env`). |
| **Tavily Web Search** | [app.tavily.com](https://app.tavily.com) | **Connect → Tavily Web Search** → paste `tvly-...` key → **Save Key**. |

---

## 2. YouTube (Google OAuth 2.0 + YouTube Data API v3)

### One-Time Setup (App Owner / Localhost)
1. Open [Google Cloud Console](https://console.cloud.google.com/) and create/select a project.
2. Go to **APIs & Services → Library** → enable **YouTube Data API v3**.
3. Go to **APIs & Services → OAuth consent screen**:
   - Select **External**, fill in App Name (`BADDIE`), and add your email under **Test users**.
   - Add scopes: `https://www.googleapis.com/auth/youtube.readonly` and `https://www.googleapis.com/auth/youtube.upload`.
4. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID** (`Web application`):
   - Add Authorized redirect URI:
     ```text
     http://127.0.0.1:8000/api/v1/oauth/youtube/callback
     ```
5. Copy the **Client ID** and **Client Secret** into `backend/.env`:
   ```env
   GOOGLE_CLIENT_ID="your-client-id.apps.googleusercontent.com"
   GOOGLE_CLIENT_SECRET="your-client-secret"
   ```
6. Restart the backend (`uvicorn`), then in the web app go to **Connect → YouTube → Continue with YouTube**.

---

## 3. Instagram (Meta Graph API OAuth 2.0)

### Prerequisites
- Your Instagram account must be a **Professional (Business or Creator)** account linked to a **Facebook Page**.

### One-Time Setup (App Owner / Localhost)
1. Open [Meta for Developers](https://developers.facebook.com/) → **My Apps → Create App**.
2. On **Add use cases**, select **Manage messaging & content on Instagram** (or **Authenticate and request data from users with Facebook Login**).
3. In your app dashboard, open **Valid OAuth Redirect URIs** and add:
   ```text
   http://127.0.0.1:8000/api/v1/oauth/instagram/callback
   ```
4. Copy **App ID** and **App Secret** from **App Settings → Basic** into `backend/.env`:
   ```env
   META_APP_ID="your-meta-app-id"
   META_APP_SECRET="your-meta-app-secret"
   ```
5. Restart the backend (`uvicorn`), then in the web app go to **Connect → Instagram → Continue with Instagram**.

*(Alternatively, paste a Graph API access token directly under **Paste API Key / Access Token**, or use **Quick Connect** with your `@handle` for local draft testing.)*

---

## 4. Google Drive, Google Sheets & Gmail

Uses the **same** `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `backend/.env`:
1. In Google Cloud Console, enable **Google Drive API**, **Google Sheets API**, and/or **Gmail API**.
2. Add these Authorized redirect URIs to your OAuth client:
   - `http://127.0.0.1:8000/api/v1/oauth/google_drive/callback`
   - `http://127.0.0.1:8000/api/v1/oauth/google_sheets/callback`
   - `http://127.0.0.1:8000/api/v1/oauth/gmail/callback`
3. In the web app, click **Connect → Continue with {Service}**.

---

## 5. GitHub (OAuth 2.0 or Personal Access Token)

- **Fastest (Personal Access Token)**:
  1. Go to GitHub → **Settings → Developer settings → Personal access tokens → Tokens (classic)** and generate a token with `repo` and `read:user`.
  2. In BADDIE: **Connect → GitHub → Paste API Key / Access Token → Save Key**.
- **OAuth 2.0 App**:
  1. Go to GitHub → **Settings → Developer settings → OAuth Apps → New OAuth App**.
  2. Set Authorization callback URL to `http://127.0.0.1:8000/api/v1/oauth/github/callback`.
  3. Add `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` to `backend/.env` and restart the backend.

---

## 6. Notion & Slack

- **Notion**: Create an integration at [notion.so/my-integrations](https://www.notion.so/my-integrations), copy the **Internal Integration Secret** (`ntn_...` / `secret_...`), and paste it in **Connect → Notion → Save Key**.
- **Slack**: Create a Slack App at [api.slack.com/apps](https://api.slack.com/apps), add `chat:write` Bot Token Scope, install to workspace, and paste the `xoxb-...` token in **Connect → Slack → Save Key**.

---

## 7. AI Coding Agents (Antigravity, Claude, Cursor, Gemini CLI)

See [README.md](../README.md#step-2-connect-baddie-mcp-to-your-coding-agent) or open **MCP Manager** in the web app to copy the client-specific `mcpServers` config.
