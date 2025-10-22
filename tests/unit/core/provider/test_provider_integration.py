"""Integration tests for provider system."""

import pytest

from src.core.provider.registry import registry
from src.core.provider.base import ProviderConfig, AuthMethod
from src.core.provider.loaders.openai import OpenAIProvider
from src.core.provider.loaders.anthropic import AnthropicProvider


@pytest.mark.asyncio
class TestProviderIntegration:
    """Integration tests for the provider system."""

    async def test_openai_provider_registration(self):
        """Test registering and using OpenAI provider."""
        config = OpenAIProvider.get_default_config()
        registry.register(OpenAIProvider, config)

        assert "openai" in registry.list_providers()

        provider = await registry.get_provider_instance("openai")
        assert provider is not None
        assert provider.name == "openai"

        # Test model listing (should work even without API key)
        models = await provider.list_models()
        assert isinstance(models, list)
        assert len(models) > 0

        # First model should be GPT-4 or similar
        first_model = models[0]
        assert "openai" in first_model.id
        assert first_model.provider == "openai"

    async def test_anthropic_provider_registration(self):
        """Test registering and using Anthropic provider."""
        config = AnthropicProvider.get_default_config()
        registry.register(AnthropicProvider, config)

        assert "anthropic" in registry.list_providers()

        provider = await registry.get_provider_instance("anthropic")
        assert provider is not None
        assert provider.name == "anthropic"

        # Test model listing
        models = await provider.list_models()
        assert isinstance(models, list)
        assert len(models) > 0

        # Should have Claude models
        first_model = models[0]
        assert "anthropic" in first_model.id
        assert "claude" in first_model.name.lower()

    async def test_provider_health_check(self):
        """Test provider health checks."""
        # Register providers
        openai_config = OpenAIProvider.get_default_config()
        registry.register(OpenAIProvider, openai_config)

        anthropic_config = AnthropicProvider.get_default_config()
        registry.register(AnthropicProvider, anthropic_config)

        # Run health checks
        health_results = await registry.health_check_all()

        assert "openai" in health_results
        assert "anthropic" in health_results

        # Health results should have expected structure
        for provider_name, result in health_results.items():
            assert "status" in result
            assert "provider" in result
            assert result["provider"] == provider_name

    async def test_auto_discovery(self):
        """Test auto-discovery of provider implementations."""
        # Clear registry first
        registry._providers.clear()
        registry._configs.clear()
        registry._instances.clear()

        # Auto-discover providers
        registry.auto_discover_providers()

        # Should find our provider implementations
        providers = registry.list_providers()
        assert len(providers) >= 2  # At least OpenAI and Anthropic

        # Should be able to get instances
        for provider_name in providers:
            provider = await registry.get_provider_instance(provider_name)
            assert provider is not None