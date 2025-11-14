"""Tests for model module."""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
import yaml

from src.cli.model.manager import ModelManager


class TestModelManager:
    """Test ModelManager functionality."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        with tempfile.TemporaryDirectory() as temp:
            yield Path(temp)

    @pytest.fixture
    def model_manager(self, temp_dir, monkeypatch):
        """Create ModelManager with temporary config."""
        manager = ModelManager()
        # Override config directly
        manager.config = {
            'model': {'provider': 'deepseek', 'name': 'deepseek-chat'}
        }
        # Mock credentials file
        manager.auth_manager.credentials_file = temp_dir / 'credentials.yaml'
        return manager

    def test_get_available_models_for_provider_deepseek(self, model_manager):
        """Test getting DeepSeek models."""
        models = model_manager.get_available_models_for_provider('deepseek', {})
        assert 'deepseek-chat' in models
        assert 'deepseek-coder' in models

    def test_get_available_models_for_provider_azure_with_creds(self, model_manager):
        """Test getting Azure models with credentials."""
        creds = {'deployment_name': 'gpt-4-turbo'}
        models = model_manager.get_available_models_for_provider('azure', creds)
        assert 'gpt-4-turbo' in models

    def test_get_available_models_for_provider_azure_no_creds(self, model_manager):
        """Test getting Azure models without credentials."""
        models = model_manager.get_available_models_for_provider('azure', {})
        assert 'gpt-4' in models
        assert 'gpt-35-turbo' in models

    def test_get_all_available_models(self, model_manager):
        """Test getting all available models."""
        # Mock some stored credentials
        model_manager.auth_manager.store_credentials('azure', {'deployment_name': 'gpt-5'})

        models = model_manager.get_all_available_models()
        assert 'deepseek-chat' in models
        assert 'deepseek-coder' in models
        assert 'gpt-5' in models

    def test_validate_model_availability_available(self, model_manager):
        """Test model availability validation for available model."""
        # Mock credentials
        model_manager.auth_manager.store_credentials('azure', {'deployment_name': 'gpt-5'})

        assert model_manager.validate_model_availability('gpt-5')

    def test_validate_model_availability_unavailable(self, model_manager):
        """Test model availability validation for unavailable model."""
        assert not model_manager.validate_model_availability('nonexistent-model')

    @patch('builtins.print')
    def test_handle_current(self, mock_print, model_manager):
        """Test handle_current method."""
        model_manager.handle_current()
        # Check that print was called with expected content
        calls = [call.args[0] for call in mock_print.call_args_list]
        assert any("Current Model" in call for call in calls)
        assert any("deepseek-chat" in call for call in calls)

    @patch('builtins.print')
    def test_handle_list_no_providers(self, mock_print, model_manager):
        """Test handle_list with no configured providers."""
        model_manager.handle_list()
        calls = [call.args[0] for call in mock_print.call_args_list]
        assert any("No providers configured" in call for call in calls)

    @patch('builtins.print')
    def test_handle_list_with_providers(self, mock_print, model_manager):
        """Test handle_list with configured providers."""
        # Add Azure credentials
        model_manager.auth_manager.store_credentials('azure', {'deployment_name': 'gpt-5'})

        model_manager.handle_list()
        calls = [call.args[0] for call in mock_print.call_args_list]
        assert any("Azure OpenAI" in call for call in calls)
        assert any("gpt-5" in call for call in calls)

    @patch('src.cli.model.manager.CONFIG_FILE', '/tmp/test_config.yaml')
    @patch('builtins.print')
    def test_handle_switch_valid_model(self, mock_print, model_manager):
        """Test handle_switch with valid model."""
        # Mock config file
        config_path = Path('/tmp/test_config.yaml')
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text('model:\n  provider: deepseek\n  name: deepseek-chat\n')

        with patch('src.cli.model.manager.CONFIG_FILE', str(config_path)):
            model_manager.handle_switch('deepseek-coder')

        # Check that config was updated
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        assert config['model']['name'] == 'deepseek-coder'
        assert config['model']['provider'] == 'deepseek'

        # Check print output
        calls = [call.args[0] for call in mock_print.call_args_list]
        assert any("Successfully switched" in call for call in calls)

    @patch('builtins.print')
    def test_handle_switch_invalid_model(self, mock_print, model_manager):
        """Test handle_switch with invalid model."""
        model_manager.handle_switch('invalid-model')

        calls = [call.args[0] for call in mock_print.call_args_list]
        assert any("not available" in call for call in calls)