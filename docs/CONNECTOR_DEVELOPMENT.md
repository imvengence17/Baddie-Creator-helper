# BADDIE — Connector Development Guide

Every connector implements the abstract `BaseConnector` contract (`backend/app/integrations/base.py`):

```python
class BaseConnector(ABC):
    def get_metadata(self) -> ConnectorMetadata: ...
    def get_capabilities(self) -> list[ConnectorCapability]: ...
    def get_auth_config(self) -> AuthConfig: ...
    async def connect(self, credentials: dict) -> ConnectionResult: ...
    async def disconnect(self, connection_id: str) -> bool: ...
    async def health_check(self, connection_id: str) -> HealthStatus: ...
    async def execute_action(self, connection_id: str, action: str, payload: dict) -> ActionResult: ...
    def validate_permissions(self, granted_scopes: list[str], action: str) -> bool: ...
```

## Rollout Order
1. BADDIE Internal (`baddie_internal`)
2. GitHub (`github`)
3. Google Drive (`google_drive`)
4. Google Sheets (`google_sheets`)
5. Notion (`notion`)
6. Gmail (`gmail`)
7. YouTube (`youtube`)
8. Instagram (`instagram`)

Connectors without live credentials run in explicit **Simulated** mode (`status = "simulated"`) and never claim to be connected to a live provider.
