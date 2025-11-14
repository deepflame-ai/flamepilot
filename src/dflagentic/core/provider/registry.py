"""Provider registry for managing model providers.

This module provides a registry pattern for registering and discovering
model providers with dynamic loading capabilities.
"""

import asyncio
from typing import Dict, List, Optional, Type, Any
from pathlib import Path
import importlib
import inspect

from .base import Provider, ProviderConfig, ModelInfo


class ProviderRegistry:
    """Registry for managing model providers."""

    def __init__(self):
        self._providers: Dict[str, Type[Provider]] = {}
        self._instances: Dict[str, Provider] = {}
        self._configs: Dict[str, ProviderConfig] = {}

    def register(self, provider_class: Type[Provider], config: ProviderConfig) -> None:
        """Register a provider class with its configuration."""
        provider_name = config.name
        self._providers[provider_name] = provider_class
        self._configs[provider_name] = config

    def unregister(self, provider_name: str) -> None:
        """Unregister a provider."""
        if provider_name in self._providers:
            del self._providers[provider_name]
        if provider_name in self._configs:
            del self._configs[provider_name]
        if provider_name in self._instances:
            del self._instances[provider_name]

    def get_provider_class(self, provider_name: str) -> Optional[Type[Provider]]:
        """Get a provider class by name."""
        return self._providers.get(provider_name)

    def get_config(self, provider_name: str) -> Optional[ProviderConfig]:
        """Get provider configuration by name."""
        return self._configs.get(provider_name)

    def list_providers(self) -> List[str]:
        """List all registered provider names."""
        return list(self._providers.keys())

    def list_available_providers(self) -> List[str]:
        """List providers that have valid configurations."""
        return [name for name in self._providers.keys() if name in self._configs]

    async def get_provider_instance(self, provider_name: str) -> Optional[Provider]:
        """Get or create a provider instance."""
        if provider_name not in self._providers:
            return None

        if provider_name not in self._instances:
            config = self._configs.get(provider_name)
            if not config:
                return None

            provider_class = self._providers[provider_name]
            self._instances[provider_name] = provider_class(config)

        return self._instances[provider_name]

    async def list_all_models(self) -> List[ModelInfo]:
        """List all models from all available providers."""
        all_models = []
        tasks = []

        for provider_name in self.list_available_providers():
            provider = await self.get_provider_instance(provider_name)
            if provider:
                tasks.append(provider.list_models())

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, list):
                    all_models.extend(result)
                # Log exceptions but continue

        return all_models

    async def find_models_by_capability(self, capability: str) -> List[ModelInfo]:
        """Find models that support a specific capability."""
        all_models = await self.list_all_models()
        return [model for model in all_models if capability in [cap.value for cap in model.capabilities]]

    def auto_discover_providers(self, loaders_path: Optional[Path] = None) -> None:
        """Auto-discover provider implementations from loaders directory."""
        if loaders_path is None:
            # Default to the loaders directory relative to this file
            loaders_path = Path(__file__).parent / "loaders"

        if not loaders_path.exists():
            return

        for py_file in loaders_path.glob("*.py"):
            if py_file.name.startswith("__"):
                continue

            module_name = py_file.stem
            try:
                # Import the module
                module = importlib.import_module(f"src.core.provider.loaders.{module_name}")

                # Find provider classes in the module
                for name, obj in inspect.getmembers(module):
                    if (inspect.isclass(obj) and
                        issubclass(obj, Provider) and
                        obj != Provider):
                        # Try to get default config from the class
                        if hasattr(obj, 'get_default_config'):
                            config = obj.get_default_config()
                            self.register(obj, config)

            except Exception as e:
                # Log error but continue with other providers
                print(f"Failed to load provider {module_name}: {e}")

    async def health_check_all(self) -> Dict[str, Dict[str, Any]]:
        """Perform health checks on all providers."""
        results = {}
        tasks = []

        for provider_name in self.list_available_providers():
            provider = await self.get_provider_instance(provider_name)
            if provider:
                tasks.append((provider_name, provider.health_check()))

        if tasks:
            # Execute health checks concurrently
            health_results = await asyncio.gather(*[task[1] for task in tasks], return_exceptions=True)
            for (provider_name, _), result in zip(tasks, health_results):
                if isinstance(result, dict):
                    results[provider_name] = result
                else:
                    results[provider_name] = {
                        "status": "error",
                        "provider": provider_name,
                        "error": str(result)
                    }

        return results


# Global registry instance
registry = ProviderRegistry()


__all__ = [
    "ProviderRegistry",
    "registry"
]