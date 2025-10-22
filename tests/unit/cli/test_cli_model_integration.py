"""Integration tests for CLI model commands."""

import pytest
import sys
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile


class TestCLIModelIntegration:
    """Test CLI model command integration."""

    @pytest.fixture
    def temp_config(self, tmp_path):
        """Create temporary config file."""
        config_file = tmp_path / 'config.yaml'
        config_file.write_text("""
model:
  provider: deepseek
  name: deepseek-chat
openfoam:
  bins: [/opt/openfoam7/bin]
  bashrc_path: /opt/openfoam7/etc/bashrc
deepflame:
  bins: [/opt/deepflame/bin]
  bashrc_path: /opt/deepflame/bashrc
tools:
  timeout: 120000
""")
        return config_file

    @patch('src.cli.model.ModelManager.handle_list')
    def test_model_list_command(self, mock_handle_list, temp_config):
        """Test df-agent model list command."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'model', 'list']):
                main()

        mock_handle_list.assert_called_once()

    @patch('src.cli.model.ModelManager.handle_current')
    def test_model_current_command(self, mock_handle_current, temp_config):
        """Test df-agent model current command."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'model', 'current']):
                main()

        mock_handle_current.assert_called_once()

    @patch('src.cli.model.ModelManager.handle_switch')
    def test_model_switch_command(self, mock_handle_switch, temp_config):
        """Test df-agent model switch command."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'model', 'switch', 'gpt-4']):
                main()

        mock_handle_switch.assert_called_once_with('gpt-4')

    @patch('src.cli.cli.OpenFOAMCLI')
    @patch('asyncio.run')
    def test_default_interactive_mode_unaffected(self, mock_asyncio_run, mock_of_cli, temp_config):
        """Test that default command still starts interactive CLI."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent']):
                main()

        mock_of_cli.assert_called_once_with(dev_mode=False)
        mock_asyncio_run.assert_called_once()

    def test_invalid_model_command(self, capsys, temp_config):
        """Test handling of invalid model subcommand."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'model', 'invalid']):
                with pytest.raises(SystemExit):
                    main()