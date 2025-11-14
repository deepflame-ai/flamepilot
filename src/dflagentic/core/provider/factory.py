"""Model factory for unified model instantiation.

This module provides a factory pattern for creating model instances
across different providers with unified interfaces.
"""

from typing import Any, Dict, Optional, Union
import asyncio

from .base import ModelInfo, Provider
from .registry import registry


class ModelFactory:
    """Factory for creating model instances across providers."""

    def __init__(self):
        self._model_cache: Dict[str, Any] = {}

    async def create_model(self, model_id: str, provider_name: Optional[str] = None, **kwargs) -> Any:
        """Create a model instance.

        Args:
            model_id: The model identifier (can include provider prefix like 'openai/gpt-4')
            provider_name: Optional provider name override
            **kwargs: Additional arguments for model creation

        Returns:
            Model instance ready for use

        Raises:
            ValueError: If model or provider is not found
        """
        # Parse model_id to extract provider if not specified
        if provider_name is None:
            if '/' in model_id:
                provider_name, model_name = model_id.split('/', 1)
            else:
                # Try to find the model across all providers
                provider_name = await self._find_provider_for_model(model_id)

        if not provider_name:
            raise ValueError(f"Could not determine provider for model '{model_id}'")

        # Get provider instance
        provider = await registry.get_provider_instance(provider_name)
        if not provider:
            raise ValueError(f"Provider '{provider_name}' not found or not configured")

        # Create the model
        try:
            model = await provider.create_model(model_id, **kwargs)
            return model
        except Exception as e:
            raise ValueError(f"Failed to create model '{model_id}' with provider '{provider_name}': {e}")

    async def _find_provider_for_model(self, model_id: str) -> Optional[str]:
        """Find which provider supports a given model."""
        # Check cache first
        if model_id in self._model_cache:
            return self._model_cache[model_id]

        # Search through all providers
        all_models = await registry.list_all_models()
        for model_info in all_models:
            if model_info.id == model_id or model_info.name == model_id:
                self._model_cache[model_id] = model_info.provider
                return model_info.provider

        return None

    async def list_available_models(self, provider_filter: Optional[str] = None) -> list[ModelInfo]:
        """List all available models, optionally filtered by provider."""
        if provider_filter:
            provider = await registry.get_provider_instance(provider_filter)
            if provider:
                return await provider.list_models()
            else:
                return []
        else:
            return await registry.list_all_models()

    async def get_model_info(self, model_id: str) -> Optional[ModelInfo]:
        """Get detailed information about a specific model."""
        all_models = await registry.list_all_models()
        for model in all_models:
            if model.id == model_id or model.name == model_id:
                return model
        return None

    async def validate_model_access(self, model_id: str) -> bool:
        """Check if a model is accessible with current credentials."""
        try:
            # Try to create the model (this will validate credentials)
            model = await self.create_model(model_id)
            return True
        except Exception:
            return False

    def clear_cache(self) -> None:
        """Clear the model cache."""
        self._model_cache.clear()


# Global factory instance
factory = ModelFactory()


__all__ = [
    "ModelFactory",
    "factory"
]