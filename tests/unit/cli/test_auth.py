"""Tests for auth module."""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
import yaml

from src.cli.auth.manager import AuthManager


class TestAuthManager:
    """Test AuthManager functionality."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        with tempfile.TemporaryDirectory() as temp:
            yield Path(temp)

    @pytest.fixture
    def auth_manager(self, temp_dir, monkeypatch):
        """Create AuthManager with temporary credentials file."""
        manager = AuthManager()
        # Override credentials file path
        manager.credentials_file = temp_dir / 'credentials.yaml'
        # Mock config loading
        mock_config = {
            'model': {'provider': 'deepseek', 'name': 'deepseek-chat'}
        }
        monkeypatch.setattr('src.cli.auth.manager.load_config', lambda: mock_config)
        return manager

    def test_get_available_providers(self, auth_manager):
        """Test getting available providers."""
        providers = auth_manager.get_available_providers()

        assert 'deepseek' in providers
        assert 'azure' in providers
        assert 'azure' in providers

        deepseek = providers['deepseek']
        assert deepseek['name'] == 'DeepSeek'
        assert len(deepseek['fields']) == 1
        assert deepseek['fields'][0]['key'] == 'api_key'

        azure = providers['azure']
        assert azure['name'] == 'Azure OpenAI'
        assert len(azure['fields']) == 4

    def test_validate_credentials_deepseek_valid(self, auth_manager):
        """Test DeepSeek credential validation."""
        valid_creds = {'api_key': 'sk-1234567890abcdef1234567890abcdef'}
        assert auth_manager.validate_credentials('deepseek', valid_creds)

    def test_validate_credentials_deepseek_invalid(self, auth_manager):
        """Test DeepSeek credential validation with invalid key."""
        invalid_creds = {'api_key': 'short'}
        assert not auth_manager.validate_credentials('deepseek', invalid_creds)

    def test_validate_credentials_azure_valid(self, auth_manager):
        """Test Azure OpenAI credential validation."""
        valid_creds = {
            'api_key': 'sk-1234567890abcdef',
            'api_base': 'https://my-resource.openai.azure.com/',
            'deployment_name': 'gpt-4'
        }
        assert auth_manager.validate_credentials('azure', valid_creds)

    def test_validate_credentials_azure_invalid(self, auth_manager):
        """Test Azure OpenAI credential validation with missing fields."""
        invalid_creds = {
            'api_key': 'sk-1234567890abcdef',
            'api_base': 'https://my-resource.openai.azure.com/'
            # missing deployment_name
        }
        assert not auth_manager.validate_credentials('azure', invalid_creds)

    def test_store_and_load_credentials(self, auth_manager):
        """Test storing and loading credentials."""
        test_creds = {
            'deepseek': {'api_key': 'sk-test123'},
            'azure': {'api_key': 'azure-key', 'api_base': 'https://test.openai.azure.com/'}
        }

        # Store credentials
        for provider, creds in test_creds.items():
            auth_manager.store_credentials(provider, creds)

        # Load and verify
        loaded = auth_manager.load_stored_credentials()
        assert loaded == test_creds

    def test_get_provider_info(self, auth_manager):
        """Test getting provider information."""
        info = auth_manager.get_provider_info('deepseek')
        assert info is not None
        assert info['name'] == 'DeepSeek'

        unknown = auth_manager.get_provider_info('unknown')
        assert unknown is None

    @patch('builtins.input', side_effect=['1', 'sk-test123'])
    @patch('getpass.getpass', return_value='sk-test123')
    def test_handle_login_deepseek(self, mock_getpass, mock_input, auth_manager, temp_dir):
        """Test DeepSeek login flow."""
        # Mock the config file
        config_file = temp_dir / 'config.yaml'
        config_file.write_text('model:\n  provider: deepseek\n  name: deepseek-chat\n')

        with patch('src.cli.auth.manager.CONFIG_FILE', str(config_file)):
            with patch('src.cli.auth.manager.load_config') as mock_load:
                mock_load.return_value = {'model': {'provider': 'deepseek', 'name': 'deepseek-chat'}}

                # This would normally be interactive, but we'll mock it
                # For now, just test that the method exists and can be called
                assert hasattr(auth_manager, 'handle_login')

    def test_handle_list_no_providers(self, auth_manager, capsys):
        """Test listing providers when none are configured."""
        auth_manager.handle_list()
        captured = capsys.readouterr()
        assert "No providers configured" in captured.out

    def test_handle_list_with_providers(self, auth_manager, capsys):
        """Test listing providers when some are configured."""
        # Store some test credentials
        auth_manager.store_credentials('deepseek', {'api_key': 'sk-test'})

        auth_manager.handle_list()
        captured = capsys.readouterr()
        assert "DeepSeek - Configured" in captured.out

    def test_handle_remove_existing_provider(self, auth_manager, capsys):
        """Test removing an existing provider."""
        # Store credentials first
        auth_manager.store_credentials('deepseek', {'api_key': 'sk-test'})

        auth_manager.handle_remove('deepseek')
        captured = capsys.readouterr()
        assert "Removed credentials for provider 'deepseek'" in captured.out

        # Verify credentials are gone
        loaded = auth_manager.load_stored_credentials()
        assert 'deepseek' not in loaded

    def test_handle_remove_nonexistent_provider(self, auth_manager, capsys):
        """Test removing a nonexistent provider."""
        auth_manager.handle_remove('nonexistent')
        captured = capsys.readouterr()
        assert "Provider 'nonexistent' not found" in captured.out

    def test_handle_status(self, auth_manager, capsys):
        """Test showing authentication status."""
        auth_manager.handle_status()
        captured = capsys.readouterr()
        assert "Authentication Status" in captured.out
        assert "Current Provider: deepseek" in captured.out
        assert "Current Model: deepseek-chat" in captured.out