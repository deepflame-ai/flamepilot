"""Anthropic provider implementation."""

import os
from typing import List, Any, Dict

from ..base import Provider, ProviderConfig, ModelInfo, ModelCapability, AuthMethod


class AnthropicProvider(Provider):
    """Anthropic provider implementation."""

    @classmethod
    def get_default_config(cls) -> ProviderConfig:
        """Get default configuration for Anthropic provider."""
        return ProviderConfig(
            name="anthropic",
            display_name="Anthropic",
            base_url="https://api.anthropic.com",
            auth_method=AuthMethod.BEARER_TOKEN,
            auth_config={
                "api_key_env": "ANTHROPIC_API_KEY"
            },
            headers={
                "anthropic-version": "2023-06-01"
            },
            supported_capabilities=[
                ModelCapability.TEXT_GENERATION,
                ModelCapability.TOOL_CALLING,
                ModelCapability.VISION
            ]
        )

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self._client: Any = None  # Would be anthropic.AsyncAnthropic in real implementation

    async def _get_client(self) -> Any:
        """Get or create Anthropic client."""
        if self._client is None:
            api_key = os.getenv(self.config.auth_config.get("api_key_env", "ANTHROPIC_API_KEY"))
            if not api_key:
                raise ValueError(f"Anthropic API key not found in environment variable")

            # In real implementation, this would create an anthropic client
            # For now, we'll simulate the client
            self._client = {
                "api_key": api_key,
                "base_url": self.config.base_url,
                "headers": self.config.headers
            }
        return self._client

    async def list_models(self) -> List[ModelInfo]:
        """List available Anthropic models."""
        # Return known Anthropic models
        return [
            ModelInfo(
                id="anthropic/claude-3-5-sonnet-20241022",
                name="claude-3-5-sonnet-20241022",
                provider="anthropic",
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.TOOL_CALLING, ModelCapability.VISION],
                context_window=200000
            ),
            ModelInfo(
                id="anthropic/claude-3-5-haiku-20241022",
                name="claude-3-5-haiku-20241022",
                provider="anthropic",
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.TOOL_CALLING, ModelCapability.VISION],
                context_window=200000
            ),
            ModelInfo(
                id="anthropic/claude-3-opus-20240229",
                name="claude-3-opus-20240229",
                provider="anthropic",
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.TOOL_CALLING, ModelCapability.VISION],
                context_window=200000
            ),
            ModelInfo(
                id="anthropic/claude-3-sonnet-20240229",
                name="claude-3-sonnet-20240229",
                provider="anthropic",
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.TOOL_CALLING, ModelCapability.VISION],
                context_window=200000
            ),
            ModelInfo(
                id="anthropic/claude-3-haiku-20240307",
                name="claude-3-haiku-20240307",
                provider="anthropic",
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.TOOL_CALLING, ModelCapability.VISION],
                context_window=200000
            )
        ]

    async def create_model(self, model_id: str, **kwargs) -> Any:
        """Create an Anthropic model instance."""
        client = await self._get_client()

        # Extract model name from full ID (remove provider prefix)
        if '/' in model_id:
            _, model_name = model_id.split('/', 1)
        else:
            model_name = model_id

        # Return configured client for use with LiteLLM or direct Anthropic calls
        return {
            "client": client,
            "model": model_name,
            "provider": "anthropic",
            **kwargs
        }

    async def validate_credentials(self) -> bool:
        """Validate Anthropic credentials."""
        try:
            client = await self._get_client()
            # In real implementation, this would make a test API call
            # For now, just check if API key exists
            return bool(client.get("api_key"))
        except Exception:
            return False

    def get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        api_key = os.getenv(self.config.auth_config.get("api_key_env", "ANTHROPIC_API_KEY"))
        if not api_key:
            return {}
        headers = dict(self.config.headers)
        headers["x-api-key"] = api_key
        return headers