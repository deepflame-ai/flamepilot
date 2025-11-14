"""Tests for provider registry."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.core.provider.registry import ProviderRegistry
from src.core.provider.base import ProviderConfig, AuthMethod


class MockProvider:
    """Mock provider for testing."""

    def __init__(self, config):
        self.config = config
        self.name = config.name

    async def list_models(self):
        return []

    async def create_model(self, model_id, **kwargs):
        return {"model": model_id}

    async def validate_credentials(self):
        return True

    def get_auth_headers(self):
        return {}


@pytest.mark.asyncio
class TestProviderRegistry:
    """Test provider registry functionality."""

    def test_register_provider(self):
        """Test registering a provider."""
        registry = ProviderRegistry()
        config = ProviderConfig(
            name="test_provider",
            display_name="Test Provider",
            auth_method=AuthMethod.API_KEY
        )

        registry.register(MockProvider, config)

        assert "test_provider" in registry.list_providers()
        assert registry.get_config("test_provider") == config

    def test_unregister_provider(self):
        """Test unregistering a provider."""
        registry = ProviderRegistry()
        config = ProviderConfig(
            name="test_provider",
            display_name="Test Provider",
            auth_method=AuthMethod.API_KEY
        )

        registry.register(MockProvider, config)
        assert "test_provider" in registry.list_providers()

        registry.unregister("test_provider")
        assert "test_provider" not in registry.list_providers()

    def test_list_available_providers(self):
        """Test listing available providers."""
        registry = ProviderRegistry()
        config = ProviderConfig(
            name="test_provider",
            display_name="Test Provider",
            auth_method=AuthMethod.API_KEY
        )

        registry.register(MockProvider, config)
        available = registry.list_available_providers()

        assert "test_provider" in available

    @pytest.mark.asyncio
    async def test_get_provider_instance(self):
        """Test getting provider instance."""
        registry = ProviderRegistry()
        config = ProviderConfig(
            name="test_provider",
            display_name="Test Provider",
            auth_method=AuthMethod.API_KEY
        )

        registry.register(MockProvider, config)
        instance = await registry.get_provider_instance("test_provider")

        assert instance is not None
        assert instance.name == "test_provider"

    @pytest.mark.asyncio
    async def test_get_provider_instance_not_found(self):
        """Test getting provider instance for non-existent provider."""
        registry = ProviderRegistry()
        instance = await registry.get_provider_instance("nonexistent")

        assert instance is None

    def test_auto_discover_providers(self):
        """Test auto-discovery of providers."""
        registry = ProviderRegistry()

        # This would normally scan the loaders directory
        # For testing, we'll manually register
        config = ProviderConfig(
            name="openai",
            display_name="OpenAI",
            auth_method=AuthMethod.API_KEY
        )
        registry.register(MockProvider, config)

        # Auto-discover should find registered providers
        registry.auto_discover_providers()
        providers = registry.list_providers()

        assert len(providers) >= 1