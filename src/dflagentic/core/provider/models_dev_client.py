"""Models.dev API client for fetching model and provider data.

This module provides an HTTP client for the Models.dev API, which serves
as a unified database of model providers and their capabilities.
"""

import asyncio
import json
from typing import Dict, List, Any, Optional
from pathlib import Path
import time
import httpx

from .base import ModelInfo, ModelCapability


class ModelsDevClient:
    """HTTP client for Models.dev API."""

    BASE_URL = "https://models.dev"
    API_ENDPOINT = f"{BASE_URL}/api.json"
    LOGO_BASE_URL = f"{BASE_URL}/logos"

    def __init__(self, cache_dir: Optional[Path] = None, cache_ttl: int = 900):  # 15 minutes
        self.cache_dir = cache_dir or Path.home() / ".cache" / "models_dev"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_ttl = cache_ttl
        self._cache_file = self.cache_dir / "models_data.json"
        self._last_fetch = 0
        self._cached_data: Optional[Dict[str, Any]] = None

    async def fetch_models_data(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Fetch models data from Models.dev API with caching."""
        current_time = time.time()

        # Check if we have valid cached data
        if (not force_refresh and
            self._cached_data is not None and
            current_time - self._last_fetch < self.cache_ttl):
            return self._cached_data

        # Try to load from file cache first
        if not force_refresh and self._cache_file.exists():
            try:
                with open(self._cache_file, 'r') as f:
                    cached = json.load(f)
                    cache_time = cached.get('timestamp', 0)
                    if current_time - cache_time < self.cache_ttl:
                        self._cached_data = cached['data']
                        self._last_fetch = cache_time
                        return self._cached_data
            except Exception:
                # Cache file corrupted, continue to fetch
                pass

        # Fetch from API
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(self.API_ENDPOINT)
                response.raise_for_status()
                data = response.json()

                # Cache the data
                self._cached_data = data
                self._last_fetch = current_time

                # Save to file cache
                cache_entry = {
                    'timestamp': current_time,
                    'data': data
                }
                with open(self._cache_file, 'w') as f:
                    json.dump(cache_entry, f, indent=2)

                return data

        except Exception as e:
            # If API fails and we have cached data, return it
            if self._cached_data is not None:
                return self._cached_data
            raise RuntimeError(f"Failed to fetch models data from Models.dev: {e}")

    async def get_providers(self) -> List[Dict[str, Any]]:
        """Get list of all providers."""
        data = await self.fetch_models_data()
        return data.get('providers', [])

    async def get_models(self) -> List[Dict[str, Any]]:
        """Get list of all models."""
        data = await self.fetch_models_data()
        return data.get('models', [])

    async def get_provider_by_id(self, provider_id: str) -> Optional[Dict[str, Any]]:
        """Get provider details by ID."""
        providers = await self.get_providers()
        for provider in providers:
            if provider.get('id') == provider_id:
                return provider
        return None

    async def get_models_by_provider(self, provider_id: str) -> List[Dict[str, Any]]:
        """Get all models for a specific provider."""
        models = await self.get_models()
        return [model for model in models if model.get('provider') == provider_id]

    def _parse_capabilities(self, model_data: Dict[str, Any]) -> List[ModelCapability]:
        """Parse model capabilities from Models.dev data."""
        capabilities = []

        # Check for tool calling
        if model_data.get('tool_calling', False):
            capabilities.append(ModelCapability.TOOL_CALLING)

        # Check for vision capabilities
        if model_data.get('vision', False):
            capabilities.append(ModelCapability.VISION)

        # Check for audio capabilities
        if model_data.get('audio', False):
            capabilities.append(ModelCapability.AUDIO)

        # Check for embeddings
        if model_data.get('embeddings', False):
            capabilities.append(ModelCapability.EMBEDDINGS)

        # Always include text generation for language models
        if model_data.get('modality') == 'text':
            capabilities.append(ModelCapability.TEXT_GENERATION)

        # Check for reasoning capabilities (based on model name or specific flags)
        model_name = model_data.get('name', '').lower()
        if any(keyword in model_name for keyword in ['reasoning', 'thinking', 'o1', 'r1']):
            capabilities.append(ModelCapability.REASONING)

        return capabilities

    async def convert_to_model_info(self, model_data: Dict[str, Any]) -> ModelInfo:
        """Convert Models.dev model data to ModelInfo."""
        provider_id = model_data.get('provider', '')
        model_id = model_data.get('id', '')

        # Create full model ID with provider prefix
        full_id = f"{provider_id}/{model_id}" if provider_id else model_id

        return ModelInfo(
            id=full_id,
            name=model_data.get('name', model_id),
            provider=provider_id,
            capabilities=self._parse_capabilities(model_data),
            context_window=model_data.get('context_window'),
            pricing=model_data.get('pricing', {}),
            metadata={
                'description': model_data.get('description', ''),
                'input_pricing': model_data.get('input_pricing'),
                'output_pricing': model_data.get('output_pricing'),
                'image_pricing': model_data.get('image_pricing'),
                'request_pricing': model_data.get('request_pricing'),
                'raw_data': model_data
            }
        )

    async def get_provider_logo_url(self, provider_id: str) -> str:
        """Get the logo URL for a provider."""
        return f"{self.LOGO_BASE_URL}/{provider_id}.svg"

    async def search_models(self, query: str, capabilities: Optional[List[str]] = None) -> List[ModelInfo]:
        """Search models by name or filter by capabilities."""
        all_models_data = await self.get_models()
        results = []

        for model_data in all_models_data:
            model_info = await self.convert_to_model_info(model_data)

            # Check name match
            name_match = query.lower() in model_info.name.lower()

            # Check capability match
            capability_match = True
            if capabilities:
                model_caps = [cap.value for cap in model_info.capabilities]
                capability_match = all(cap in model_caps for cap in capabilities)

            if name_match and capability_match:
                results.append(model_info)

        return results

    def clear_cache(self) -> None:
        """Clear the cache."""
        self._cached_data = None
        self._last_fetch = 0
        if self._cache_file.exists():
            self._cache_file.unlink()


# Global client instance
client = ModelsDevClient()


__all__ = [
    "ModelsDevClient",
    "client"
]