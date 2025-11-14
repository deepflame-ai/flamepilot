"""Base provider interface and configuration.

This module defines the abstract base classes and data models for model providers.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List, Union
from pydantic import BaseModel, Field
from enum import Enum


class AuthMethod(str, Enum):
    """Authentication methods supported by providers."""
    API_KEY = "api_key"
    BEARER_TOKEN = "bearer_token"
    OAUTH2 = "oauth2"
    CUSTOM = "custom"


class ModelCapability(str, Enum):
    """Model capabilities that providers may support."""
    TEXT_GENERATION = "text_generation"
    TOOL_CALLING = "tool_calling"
    VISION = "vision"
    AUDIO = "audio"
    EMBEDDINGS = "embeddings"
    REASONING = "reasoning"
    MULTI_MODAL = "multi_modal"


class ProviderConfig(BaseModel):
    """Configuration for a model provider."""
    name: str
    display_name: str
    base_url: Optional[str] = None
    auth_method: AuthMethod = AuthMethod.API_KEY
    auth_config: Dict[str, Any] = Field(default_factory=dict)
    headers: Dict[str, str] = Field(default_factory=dict)
    timeout: int = 30
    retry_attempts: int = 3
    supported_capabilities: List[ModelCapability] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ModelInfo(BaseModel):
    """Information about a specific model."""
    id: str
    name: str
    provider: str
    capabilities: List[ModelCapability] = Field(default_factory=list)
    context_window: Optional[int] = None
    pricing: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Provider(ABC):
    """Abstract base class for model providers."""

    def __init__(self, config: ProviderConfig):
        self.config = config

    @property
    def name(self) -> str:
        """Provider name."""
        return self.config.name

    @property
    def display_name(self) -> str:
        """Human-readable provider name."""
        return self.config.display_name

    @abstractmethod
    async def list_models(self) -> List[ModelInfo]:
        """List all available models for this provider."""
        pass

    @abstractmethod
    async def create_model(self, model_id: str, **kwargs) -> Any:
        """Create a model instance for the given model ID."""
        pass

    @abstractmethod
    async def validate_credentials(self) -> bool:
        """Validate that the provider credentials are working."""
        pass

    @abstractmethod
    def get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers for API requests."""
        pass

    def supports_capability(self, capability: ModelCapability) -> bool:
        """Check if provider supports a specific capability."""
        return capability in self.config.supported_capabilities

    async def health_check(self) -> Dict[str, Any]:
        """Perform a health check on the provider."""
        try:
            is_valid = await self.validate_credentials()
            return {
                "status": "healthy" if is_valid else "unhealthy",
                "provider": self.name,
                "timestamp": "now",  # Would use datetime in real implementation
                "error": None if is_valid else "Invalid credentials"
            }
        except Exception as e:
            return {
                "status": "error",
                "provider": self.name,
                "timestamp": "now",
                "error": str(e)
            }


__all__ = [
    "AuthMethod",
    "ModelCapability",
    "ProviderConfig",
    "ModelInfo",
    "Provider"
]