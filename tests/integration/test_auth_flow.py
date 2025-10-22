"""Integration test for the complete auth flow."""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch
import yaml


class TestAuthFlowIntegration:
    """Test the complete authentication flow."""

    @pytest.fixture
    def temp_home(self, monkeypatch, tmp_path):
        """Set up temporary home directory."""
        home_dir = tmp_path / 'home'
        home_dir.mkdir()

        # Set HOME environment variable
        monkeypatch.setenv('HOME', str(home_dir))

        # Create config file
        config_dir = tmp_path / 'config'
        config_dir.mkdir()
        config_file = config_dir / 'config.yaml'
        config_file.write_text("""
model:
  provider: deepseek
  name: deepseek-chat
openfoam:
  bins: [/opt/openfoam/bin]
  bashrc_path: /opt/openfoam/etc/bashrc
deepflame:
  bins: [/opt/deepflame/bin]
  bashrc_path: /opt/deepflame/etc/bashrc
tools:
  timeout: 120000
""")

        return {
            'home': home_dir,
            'config': config_file
        }

    def test_complete_deepseek_auth_flow(self, temp_home):
        """Test complete DeepSeek authentication flow."""
        from src.cli.auth import AuthManager

        # Mock user inputs for DeepSeek
        with patch('builtins.input', return_value='1'):  # Select DeepSeek
            with patch('getpass.getpass', return_value='sk-test1234567890abcdef1234567890abcdef'):
                with patch('src.cli.auth.load_config') as mock_load:
                    mock_load.return_value = {'model': {'provider': 'deepseek', 'name': 'deepseek-chat'}}
                    with patch('src.cli.auth.CONFIG_FILE', str(temp_home['config'])):

                        manager = AuthManager()
                        manager.handle_login()

        # Check that credentials were stored
        assert manager.credentials_file.exists()
        stored = manager.load_stored_credentials()
        assert 'deepseek' in stored
        assert stored['deepseek']['api_key'] == 'sk-test1234567890abcdef1234567890abcdef'

        # Check that config was updated
        with open(temp_home['config'], 'r') as f:
            config = yaml.safe_load(f)
        assert config['model']['provider'] == 'deepseek'
        assert config['model']['name'] == 'deepseek-chat'

    def test_complete_azure_auth_flow(self, temp_home):
        """Test complete Azure OpenAI authentication flow."""
        from src.cli.auth import AuthManager

        # Mock user inputs for Azure OpenAI
        inputs = [
            '2',  # Select Azure OpenAI
            'https://my-resource.openai.azure.com/',  # API Base
            '2023-12-01-preview',  # API Version
            'gpt-4'  # Deployment Name
        ]

        with patch('builtins.input', side_effect=inputs):
            with patch('getpass.getpass', return_value='sk-azure1234567890abcdef'):
                with patch('src.cli.auth.load_config') as mock_load:
                    mock_load.return_value = {'model': {'provider': 'deepseek', 'name': 'deepseek-chat'}}
                    with patch('src.cli.auth.CONFIG_FILE', str(temp_home['config'])):

                        manager = AuthManager()
                        manager.handle_login()

        # Check that credentials were stored
        assert manager.credentials_file.exists()
        stored = manager.load_stored_credentials()
        assert 'azure' in stored
        creds = stored['azure']
        assert creds['api_key'] == 'sk-azure1234567890abcdef'
        assert creds['api_base'] == 'https://my-resource.openai.azure.com/'
        assert creds['api_version'] == '2023-12-01-preview'
        assert creds['deployment_name'] == 'gpt-4'

        # Check that config was updated
        with open(temp_home['config'], 'r') as f:
            config = yaml.safe_load(f)
        assert config['model']['provider'] == 'azure'
        assert config['model']['name'] == 'gpt-4'

    def test_auth_status_after_login(self, temp_home, capsys):
        """Test auth status shows correct information after login."""
        from src.cli.auth import AuthManager

        # First, simulate a login
        with patch('builtins.input', return_value='1'):
            with patch('getpass.getpass', return_value='sk-test1234567890abcdef'):
                with patch('src.cli.auth.load_config') as mock_load:
                    mock_load.return_value = {'model': {'provider': 'deepseek', 'name': 'deepseek-chat'}}
                    with patch('src.cli.auth.CONFIG_FILE', str(temp_home['config'])):

                        manager = AuthManager()
                        manager.handle_login()

        # Now check status
        with patch('src.cli.auth.load_config') as mock_load:
            mock_load.return_value = {'model': {'provider': 'deepseek', 'name': 'deepseek-chat'}}
            manager.handle_status()

        captured = capsys.readouterr()
        assert "Current Provider: deepseek" in captured.out
        assert "Current Model: deepseek-chat" in captured.out
        assert "Configured Providers: 1" in captured.out

    def test_remove_provider(self, temp_home):
        """Test removing a provider."""
        from src.cli.auth import AuthManager

        # First, add a provider
        with patch('builtins.input', return_value='1'):
            with patch('getpass.getpass', return_value='sk-test1234567890abcdef'):
                with patch('src.cli.auth.load_config') as mock_load:
                    mock_load.return_value = {'model': {'provider': 'deepseek', 'name': 'deepseek-chat'}}
                    with patch('src.cli.auth.CONFIG_FILE', str(temp_home['config'])):

                        manager = AuthManager()
                        manager.handle_login()

        # Verify it was added
        stored = manager.load_stored_credentials()
        assert 'deepseek' in stored

        # Remove it
        manager.handle_remove('deepseek')

        # Verify it was removed
        stored = manager.load_stored_credentials()
        assert 'deepseek' not in stored

        # Check config was reset
        with open(temp_home['config'], 'r') as f:
            config = yaml.safe_load(f)
        assert config['model']['provider'] == 'deepseek'  # Should still be deepseek as default
        assert config['model']['name'] == 'deepseek-chat'