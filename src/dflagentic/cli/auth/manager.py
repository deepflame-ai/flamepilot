"""Authentication module for df-agent CLI."""

import os
import sys
import getpass
from pathlib import Path
from typing import Dict, Any, Optional
import yaml

# Add src to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dflagentic.config import load_config, CONFIG_FILE


class AuthManager:
    """Manages authentication for different model providers."""

    def __init__(self):
        self.config = load_config()
        self.credentials_file = Path.home() / '.df-agent' / 'credentials.yaml'
        self.credentials_file.parent.mkdir(parents=True, exist_ok=True)

    def handle_login(self):
        """Handle the auth login flow."""
        print("🔐 DeepFlame Agent Authentication")
        print("=" * 40)

        # Show available providers
        providers = self.get_available_providers()
        print("\nAvailable providers:")
        for i, (key, provider) in enumerate(providers.items(), 1):
            print(f"  {i}. {provider['name']}")

        # Get user choice
        while True:
            try:
                choice = input("\nSelect provider (number): ").strip()
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(providers):
                    provider_key = list(providers.keys())[choice_idx]
                    break
                else:
                    print("Invalid choice. Please select a valid number.")
            except ValueError:
                print("Please enter a number.")

        provider = providers[provider_key]
        print(f"\nSelected: {provider['name']}")

        # Collect credentials
        credentials = {}
        for field in provider['fields']:
            if field['type'] == 'password':
                credentials[field['key']] = getpass.getpass(f"Enter {field['name']}: ")
            else:
                credentials[field['key']] = input(f"Enter {field['name']}: ")

        # Validate credentials
        print("\n🔍 Validating credentials...")
        if self.validate_credentials(provider_key, credentials):
            # Store credentials
            self.store_credentials(provider_key, credentials)

            # Update config
            self.update_config(provider_key, provider)

            print(f"✅ Successfully authenticated with {provider['name']}")
            print("Credentials stored securely.")
        else:
            print("❌ Credential validation failed. Please check your credentials and try again.")

    def handle_list(self):
        """List configured providers."""
        print("🔐 Configured Providers")
        print("=" * 30)

        stored_creds = self.load_stored_credentials()
        if not stored_creds:
            print("No providers configured.")
            return

        for provider_key, creds in stored_creds.items():
            provider_info = self.get_provider_info(provider_key)
            if provider_info:
                print(f"✅ {provider_info['name']} - Configured")
            else:
                print(f"⚠️  {provider_key} - Unknown provider")

    def handle_remove(self, provider: str):
        """Remove provider credentials."""
        stored_creds = self.load_stored_credentials()
        if provider not in stored_creds:
            print(f"❌ Provider '{provider}' not found.")
            return

        # Remove from stored credentials
        del stored_creds[provider]
        self.save_stored_credentials(stored_creds)

        # Remove from dflagentic.config if it was the current provider
        config = load_config()
        if config['model']['provider'] == provider:
            # Reset to default
            config['model']['provider'] = 'deepseek'
            config['model']['name'] = 'deepseek-chat'
            with open(CONFIG_FILE, 'w') as f:
                yaml.safe_dump(config, f)

        print(f"✅ Removed credentials for provider '{provider}'")

    def handle_status(self):
        """Show authentication status."""
        print("🔐 Authentication Status")
        print("=" * 30)

        config = load_config()
        current_provider = config['model']['provider']
        current_model = config['model']['name']

        print(f"Current Provider: {current_provider}")
        print(f"Current Model: {current_model}")

        stored_creds = self.load_stored_credentials()
        if stored_creds:
            print(f"\nConfigured Providers: {len(stored_creds)}")
            for provider in stored_creds.keys():
                status = "✅" if provider == current_provider else "⚪"
                print(f"  {status} {provider}")
        else:
            print("\nNo providers configured.")

    def get_available_providers(self) -> Dict[str, Dict[str, Any]]:
        """Get available providers configuration."""
        return {
            'deepseek': {
                'name': 'DeepSeek',
                'fields': [
                    {
                        'key': 'api_key',
                        'name': 'API Key',
                        'type': 'password',
                        'env_var': 'DEEPSEEK_API_KEY'
                    }
                ],
                'default_model': 'deepseek-chat'
            },
            'azure': {
                'name': 'Azure OpenAI',
                'fields': [
                    {
                        'key': 'api_key',
                        'name': 'API Key',
                        'type': 'password',
                        'env_var': 'AZURE_API_KEY'
                    },
                    {
                        'key': 'api_base',
                        'name': 'API Base URL',
                        'type': 'text',
                        'env_var': 'AZURE_API_BASE'
                    },
                    {
                        'key': 'api_version',
                        'name': 'API Version',
                        'type': 'text',
                        'env_var': 'AZURE_API_VERSION',
                        'default': '2023-12-01-preview'
                    },
                    {
                        'key': 'deployment_name',
                        'name': 'Deployment Name',
                        'type': 'text',
                        'env_var': None  # This will be used in model name
                    }
                ],
                'default_model': None  # Will be constructed from deployment_name
            }
        }

    def get_provider_info(self, provider_key: str) -> Optional[Dict[str, Any]]:
        """Get provider information."""
        providers = self.get_available_providers()
        return providers.get(provider_key)

    def validate_credentials(self, provider_key: str, credentials: Dict[str, str]) -> bool:
        """Validate provider credentials."""
        try:
            if provider_key == 'deepseek':
                # Simple validation - check if API key looks valid
                api_key = credentials.get('api_key', '')
                return api_key.startswith('sk-') and len(api_key) > 10  # Basic format check

            elif provider_key == 'azure':
                # Check required fields
                required = ['api_key', 'api_base', 'deployment_name']
                for field in required:
                    if not credentials.get(field):
                        return False
                # Basic URL validation for api_base
                api_base = credentials.get('api_base', '')
                return api_base.startswith('https://') and len(api_base) > 10

            return False
        except Exception:
            return False

    def store_credentials(self, provider_key: str, credentials: Dict[str, str]):
        """Store credentials securely."""
        stored_creds = self.load_stored_credentials()
        stored_creds[provider_key] = credentials
        self.save_stored_credentials(stored_creds)

    def load_stored_credentials(self) -> Dict[str, Dict[str, str]]:
        """Load stored credentials."""
        if not self.credentials_file.exists():
            return {}

        try:
            with open(self.credentials_file, 'r') as f:
                return yaml.safe_load(f) or {}
        except Exception:
            return {}

    def save_stored_credentials(self, credentials: Dict[str, Dict[str, str]]):
        """Save credentials to file."""
        with open(self.credentials_file, 'w') as f:
            yaml.safe_dump(credentials, f)
        # Set restrictive permissions
        self.credentials_file.chmod(0o600)

    def update_config(self, provider_key: str, provider_info: Dict[str, Any]):
        """Update config.yaml with new provider."""
        config = load_config()

        # Update model section
        config['model']['provider'] = provider_key

        if provider_key == 'deepseek':
            config['model']['name'] = provider_info['default_model']
        elif provider_key == 'azure':
            # For Azure, model name will be the deployment name
            stored_creds = self.load_stored_credentials()
            deployment_name = stored_creds[provider_key].get('deployment_name', 'gpt-4')
            config['model']['name'] = deployment_name

        # Save config
        with open(CONFIG_FILE, 'w') as f:
            yaml.safe_dump(config, f)

        print(f"Updated config.yaml to use {provider_key} provider")


def handle_auth_command(args):
    """Handle auth subcommands."""
    auth_manager = AuthManager()

    if args.auth_command == 'login':
        auth_manager.handle_login()
    elif args.auth_command == 'list':
        auth_manager.handle_list()
    elif args.auth_command == 'remove':
        auth_manager.handle_remove(args.provider)
    elif args.auth_command == 'status':
        auth_manager.handle_status()
    else:
        print("Unknown auth command. Use 'df-agent auth --help' for help.")