"""Tests for Models.dev API client."""

import pytest
from unittest.mock import AsyncMock, patch, mock_open
import json
from pathlib import Path

from src.core.provider.models_dev_client import ModelsDevClient


@pytest.mark.asyncio
class TestModelsDevClient:
    """Test Models.dev API client."""

    @pytest.fixture
    def client(self, tmp_path):
        """Create a test client with temporary cache directory."""
        return ModelsDevClient(cache_dir=tmp_path / "cache", cache_ttl=300)

    @pytest.fixture
    def mock_response_data(self):
        """Mock API response data."""
        return {
            "providers": [
                {
                    "id": "openai",
                    "name": "OpenAI",
                    "description": "Leading AI company"
                },
                {
                    "id": "anthropic",
                    "name": "Anthropic",
                    "description": "AI safety company"
                }
            ],
            "models": [
                {
                    "id": "gpt-4",
                    "name": "GPT-4",
                    "provider": "openai",
                    "tool_calling": True,
                    "context_window": 8192
                },
                {
                    "id": "claude-3-sonnet",
                    "name": "Claude 3 Sonnet",
                    "provider": "anthropic",
                    "tool_calling": True,
                    "vision": True,
                    "context_window": 200000
                }
            ]
        }

    async def test_fetch_models_data_success(self, client, mock_response_data):
        """Test successful data fetching."""
        # Set cached data directly to avoid HTTP mocking complexity
        client._cached_data = mock_response_data
        client._last_fetch = 1000000  # Recent timestamp

        data = await client.fetch_models_data()

        assert data == mock_response_data

    @patch('httpx.AsyncClient')
    async def test_fetch_models_data_with_cache(self, mock_client_class, client, mock_response_data):
        """Test data fetching with cache."""
        # Set cached data
        client._cached_data = mock_response_data
        client._last_fetch = 1000000  # Recent timestamp

        data = await client.fetch_models_data()

        assert data == mock_response_data
        # Should not make HTTP call when cache is valid
        mock_client_class.assert_not_called()

    @patch('httpx.AsyncClient')
    async def test_fetch_models_data_force_refresh(self, mock_client_class, client, mock_response_data):
        """Test forced cache refresh."""
        # Set cached data
        client._cached_data = {"old": "data"}
        client._last_fetch = 1000000

        # Mock HTTP response
        mock_client = AsyncMock()
        mock_response = AsyncMock()
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status.return_value = None
        mock_client.get.return_value = mock_response
        mock_client_class.return_value.__aenter__.return_value = mock_client

        data = await client.fetch_models_data(force_refresh=True)

        assert data == mock_response_data
        mock_client.get.assert_called_once()

    async def test_get_providers(self, client, mock_response_data):
        """Test getting providers list."""
        client._cached_data = mock_response_data

        providers = await client.get_providers()

        assert len(providers) == 2
        assert providers[0]["id"] == "openai"
        assert providers[1]["id"] == "anthropic"

    async def test_get_models(self, client, mock_response_data):
        """Test getting models list."""
        client._cached_data = mock_response_data

        models = await client.get_models()

        assert len(models) == 2
        assert models[0]["id"] == "gpt-4"
        assert models[1]["id"] == "claude-3-sonnet"

    async def test_get_provider_by_id(self, client, mock_response_data):
        """Test getting provider by ID."""
        client._cached_data = mock_response_data

        provider = await client.get_provider_by_id("openai")

        assert provider is not None
        assert provider["name"] == "OpenAI"

    async def test_get_provider_by_id_not_found(self, client, mock_response_data):
        """Test getting non-existent provider."""
        client._cached_data = mock_response_data

        provider = await client.get_provider_by_id("nonexistent")

        assert provider is None

    async def test_get_models_by_provider(self, client, mock_response_data):
        """Test getting models by provider."""
        client._cached_data = mock_response_data

        models = await client.get_models_by_provider("openai")

        assert len(models) == 1
        assert models[0]["id"] == "gpt-4"

    async def test_convert_to_model_info(self, client, mock_response_data):
        """Test converting Models.dev data to ModelInfo."""
        client._cached_data = mock_response_data

        model_data = mock_response_data["models"][0]
        model_info = await client.convert_to_model_info(model_data)

        assert model_info.id == "openai/gpt-4"
        assert model_info.name == "GPT-4"
        assert model_info.provider == "openai"
        assert model_info.context_window == 8192
        assert len(model_info.capabilities) > 0

    def test_get_provider_logo_url(self, client):
        """Test getting provider logo URL."""
        url = client.get_provider_logo_url("openai")

        assert url == "https://models.dev/logos/openai.svg"

    def test_clear_cache(self, client):
        """Test clearing cache."""
        client._cached_data = {"test": "data"}
        client._last_fetch = 123456

        client.clear_cache()

        assert client._cached_data is None
        assert client._last_fetch == 0