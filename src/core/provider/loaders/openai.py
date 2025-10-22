"""OpenAI provider implementation."""

import os
from typing import List, Any, Dict
from openai import AsyncOpenAI

from ..base import Provider, ProviderConfig, ModelInfo, ModelCapability, AuthMethod


class OpenAIProvider(Provider):
    """OpenAI provider implementation."""

    @classmethod
    def get_default_config(cls) -> ProviderConfig:
        """Get default configuration for OpenAI provider."""
        return ProviderConfig(
            name="openai",
            display_name="OpenAI",
            base_url="https://api.openai.com/v1",
            auth_method=AuthMethod.BEARER_TOKEN,
            auth_config={
                "api_key_env": "OPENAI_API_KEY"
            },
            supported_capabilities=[
                ModelCapability.TEXT_GENERATION,
                ModelCapability.TOOL_CALLING,
                ModelCapability.VISION,
                ModelCapability.EMBEDDINGS
            ]
        )

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self._client: AsyncOpenAI = None

    async def _get_client(self) -> AsyncOpenAI:
        """Get or create OpenAI client."""
        if self._client is None:
            api_key = os.getenv(self.config.auth_config.get("api_key_env", "OPENAI_API_KEY"))
            if not api_key:
                raise ValueError(f"OpenAI API key not found in environment variable")

            self._client = AsyncOpenAI(
                api_key=api_key,
                base_url=self.config.base_url,
                timeout=self.config.timeout
            )
        return self._client

    async def list_models(self) -> List[ModelInfo]:
        """List available OpenAI models."""
        try:
            client = await self._get_client()
            response = await client.models.list()

            models = []
            for model in response.data:
                # Convert OpenAI model to our ModelInfo format
                model_info = await self._convert_openai_model(model)
                if model_info:
                    models.append(model_info)

            return models
        except Exception as e:
            # Return some known models if API fails
            return await self._get_fallback_models()

    async def _convert_openai_model(self, openai_model) -> ModelInfo:
        """Convert OpenAI model object to ModelInfo."""
        model_id = openai_model.id
        capabilities = [ModelCapability.TEXT_GENERATION]

        # Determine capabilities based on model name
        if any(keyword in model_id for keyword in ['gpt-4', 'gpt-3.5']):
            capabilities.append(ModelCapability.TOOL_CALLING)

        if any(keyword in model_id for keyword in ['vision', 'gpt-4v']):
            capabilities.append(ModelCapability.VISION)

        if 'embedding' in model_id:
            capabilities.append(ModelCapability.EMBEDDINGS)

        return ModelInfo(
            id=f"openai/{model_id}",
            name=model_id,
            provider="openai",
            capabilities=capabilities,
            context_window=self._get_context_window(model_id),
            metadata={
                "openai_model": openai_model.model_dump() if hasattr(openai_model, 'model_dump') else str(openai_model)
            }
        )

    def _get_context_window(self, model_id: str) -> int:
        """Get context window for OpenAI model."""
        # Approximate context windows
        if 'gpt-4-turbo' in model_id:
            return 128000
        elif 'gpt-4' in model_id:
            return 8192
        elif 'gpt-3.5-turbo' in model_id:
            return 16385
        else:
            return 4096

    async def _get_fallback_models(self) -> List[ModelInfo]:
        """Return known OpenAI models when API is unavailable."""
        return [
            ModelInfo(
                id="openai/gpt-4",
                name="gpt-4",
                provider="openai",
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.TOOL_CALLING],
                context_window=8192
            ),
            ModelInfo(
                id="openai/gpt-4-turbo",
                name="gpt-4-turbo",
                provider="openai",
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.TOOL_CALLING, ModelCapability.VISION],
                context_window=128000
            ),
            ModelInfo(
                id="openai/gpt-3.5-turbo",
                name="gpt-3.5-turbo",
                provider="openai",
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.TOOL_CALLING],
                context_window=16385
            )
        ]

    async def create_model(self, model_id: str, **kwargs) -> Any:
        """Create an OpenAI model instance."""
        client = await self._get_client()

        # Extract model name from full ID (remove provider prefix)
        if '/' in model_id:
            _, model_name = model_id.split('/', 1)
        else:
            model_name = model_id

        # Return configured client for use with LiteLLM or direct OpenAI calls
        return {
            "client": client,
            "model": model_name,
            "provider": "openai",
            **kwargs
        }

    async def validate_credentials(self) -> bool:
        """Validate OpenAI credentials."""
        try:
            client = await self._get_client()
            # Try a simple API call to validate credentials
            await client.models.list()
            return True
        except Exception:
            return False

    def get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        api_key = os.getenv(self.config.auth_config.get("api_key_env", "OPENAI_API_KEY"))
        if not api_key:
            return {}
        return {
            "Authorization": f"Bearer {api_key}"
        }