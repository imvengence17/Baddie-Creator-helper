"""BaseConnector contract that every BADDIE integration adapter implements."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class ConnectorMetadata:
    provider_key: str
    name: str
    category: str  # ai | social | developer | productivity | communication | business | storage
    description: str
    version: str = "1.0.0"
    auth_type: str = "oauth2"  # internal | oauth2 | api_key | simulated
    required_scopes: List[str] = field(default_factory=list)


class BaseConnector(ABC):
    @abstractmethod
    def get_metadata(self) -> ConnectorMetadata: ...

    @abstractmethod
    def get_capabilities(self) -> List[str]: ...

    @abstractmethod
    def get_auth_config(self) -> Dict[str, Any]: ...

    @abstractmethod
    async def connect(self, credentials: Dict[str, Any], use_simulated: bool = False) -> Dict[str, Any]: ...

    @abstractmethod
    async def disconnect(self, connection_id: str) -> bool: ...

    @abstractmethod
    async def health_check(self, connection_id: str, is_simulated: bool = False) -> Dict[str, Any]: ...

    @abstractmethod
    async def execute_action(self, connection_id: str, action: str, payload: Dict[str, Any], is_simulated: bool = False) -> Dict[str, Any]: ...

    @abstractmethod
    def validate_permissions(self, granted_scopes: List[str], action: str) -> bool: ...
