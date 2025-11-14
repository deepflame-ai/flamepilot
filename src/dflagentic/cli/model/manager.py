"""Model management module for df-agent CLI."""

import os
import sys
from typing import Dict, Any, Optional, List
import yaml

# Add src to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dflagentic.config import load_config, CONFIG_FILE
from ..auth.manager import AuthManager


class ModelManager:
    """Manages model switching and provider validation."""

    def __init__(self):
        self.config = load_config()
        self.auth_manager = AuthManager()

    def handle_list(self):
        """List available models for configured providers."""
        print("🤖 Available Models")
        print("=" * 40)

        stored_creds = self.auth_manager.load_stored_credentials()
        if not stored_creds:
            print("No providers configured. Use 'df-agent auth login' to configure a provider first.")
            return

        current_provider = self.config['model']['provider']
        current_model = self.config['model']['name']

        for provider_key, creds in stored_creds.items():
            provider_info = self.auth_manager.get_provider_info(provider_key)
            if provider_info:
                print(f"\n📦 {provider_info['name']}")
                print("-" * 30)

                models = self.get_available_models_for_provider(provider_key, creds)
                for model in models:
                    status = ""
                    if provider_key == current_provider and model == current_model:
                        status = " ✅ (current)"
                    print(f"  • {model}{status}")

        print(f"\n💡 Current: {current_provider}/{current_model}")

    def handle_switch(self, model_name: str):
        """Switch to a different model."""
        print(f"🔄 Switching to model: {model_name}")
        print("=" * 40)

        # Find which provider has this model
        stored_creds = self.auth_manager.load_stored_credentials()
        target_provider = None

        # Check configured providers first
        for provider_key, creds in stored_creds.items():
            provider_models = self.get_available_models_for_provider(provider_key, creds)
            if model_name in provider_models:
                target_provider = provider_key
                break

        # If not found in configured providers, check default providers
        if not target_provider:
            default_providers = ['deepseek']  # Add more default providers as needed
            for provider_key in default_providers:
                if provider_key not in stored_creds:  # Only if not already configured
                    provider_models = self.get_available_models_for_provider(provider_key, {})
                    if model_name in provider_models:
                        target_provider = provider_key
                        break

        if not target_provider:
            print(f"❌ Model '{model_name}' is not available.")
            print("\nAvailable models:")
            available_models = self.get_all_available_models()
            for model in available_models:
                print(f"  • {model}")
            return

        # Update config
        self.config['model']['name'] = model_name
        self.config['model']['provider'] = target_provider

        # Save config
        with open(CONFIG_FILE, 'w') as f:
            yaml.safe_dump(self.config, f)

        provider_info = self.auth_manager.get_provider_info(target_provider)
        provider_name = provider_info['name'] if provider_info else target_provider

        print(f"✅ Successfully switched to model: {model_name}")
        print(f"Provider: {provider_name}")
        print("The change will take effect in the next CLI session.")

    def handle_current(self):
        """Show currently active model."""
        print("🎯 Current Model")
        print("=" * 30)

        current_provider = self.config['model']['provider']
        current_model = self.config['model']['name']

        provider_info = self.auth_manager.get_provider_info(current_provider)
        provider_name = provider_info['name'] if provider_info else current_provider

        print(f"Provider: {provider_name}")
        print(f"Model: {current_model}")
        print(f"Full ID: {current_provider}/{current_model}")

    def get_available_models_for_provider(self, provider_key: str, credentials: Dict[str, str]) -> List[str]:
        """Get available models for a specific provider."""
        if provider_key == 'deepseek':
            # DeepSeek models are always available (default provider)
            return [
                'deepseek-chat',
                'deepseek-coder'
            ]
        elif provider_key == 'azure':
            # For Azure, models are deployment names, so we return the configured deployment
            if credentials:
                deployment_name = credentials.get('deployment_name', 'gpt-4')
                return [deployment_name]
            else:
                # If no credentials, show common Azure models
                return ['gpt-4', 'gpt-35-turbo', 'gpt-4-turbo']

        return []

    def get_all_available_models(self) -> List[str]:
        """Get all available models across configured providers."""
        models = []
        stored_creds = self.auth_manager.load_stored_credentials()

        # Always include DeepSeek models (default provider)
        deepseek_models = self.get_available_models_for_provider('deepseek', {})
        models.extend(deepseek_models)

        # Add models from dflagentic.configured providers
        for provider_key, creds in stored_creds.items():
            if provider_key != 'deepseek':  # Already added above
                provider_models = self.get_available_models_for_provider(provider_key, creds)
                models.extend(provider_models)

        return models

    def validate_model_availability(self, model_name: str) -> bool:
        """Validate if a model is available for configured providers."""
        available_models = self.get_all_available_models()
        return model_name in available_models


def handle_model_command(args):
    """Handle model subcommands."""
    model_manager = ModelManager()

    if args.model_command == 'list':
        model_manager.handle_list()
    elif args.model_command == 'switch':
        model_manager.handle_switch(args.model)
    elif args.model_command == 'current':
        model_manager.handle_current()
    else:
        print("Unknown model command. Use 'df-agent model --help' for help.")