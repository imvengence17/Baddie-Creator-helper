# BADDIE — Security Architecture

- **Secret Encryption at Rest**: All OAuth tokens and API secrets are stored in `encrypted_secrets` using authenticated symmetric encryption (`Fernet` derived from `BADDIE_ENCRYPTION_KEY`), never in plaintext columns.
- **API Key Hashing**: Workspace API keys (`baddie_...`) are hashed with SHA-256 before persistence; the plaintext key is shown once at creation.
- **Workspace Isolation & RBAC**: Every `/api/v1` query filters by `workspace_id` and verifies `WorkspaceMember` role (`owner`, `admin`, `builder`, `operator`, `viewer`).
- **Approval Enforcement**: `WRITE`, `PUBLISH`, and `DELETE` actions require an `Approval` matching the exact canonicalized `action_hash`. Requesters cannot approve their own actions.
- **SSRF & Input Validation**: Outbound HTTP nodes validate URLs and block private/metadata IP ranges (`127.0.0.0/8`, `169.254.0.0/16`, `10.0.0.0/8`, etc.).
- **Log Redaction**: Authorization headers, passwords, API keys, and tokens are never logged.
