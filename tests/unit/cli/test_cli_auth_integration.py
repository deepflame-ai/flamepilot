"""Integration tests for CLI auth commands."""

import pytest
import sys
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile


class TestCLIAuthIntegration:
    """Test CLI auth command integration."""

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

    @patch('src.cli.auth.AuthManager.handle_login')
    def test_auth_login_command(self, mock_handle_login, temp_config):
        """Test df-agent auth login command."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'auth', 'login']):
                main()

        mock_handle_login.assert_called_once()

    @patch('src.cli.auth.AuthManager.handle_list')
    def test_auth_list_command(self, mock_handle_list, temp_config):
        """Test df-agent auth list command."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'auth', 'list']):
                main()

        mock_handle_list.assert_called_once()

    @patch('src.cli.auth.AuthManager.handle_remove')
    def test_auth_remove_command(self, mock_handle_remove, temp_config):
        """Test df-agent auth remove command."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'auth', 'remove', 'deepseek']):
                main()

        mock_handle_remove.assert_called_once_with('deepseek')

    @patch('src.cli.auth.AuthManager.handle_status')
    def test_auth_status_command(self, mock_handle_status, temp_config):
        """Test df-agent auth status command."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'auth', 'status']):
                main()

        mock_handle_status.assert_called_once()

    @patch('src.cli.cli.OpenFOAMCLI')
    @patch('asyncio.run')
    def test_default_interactive_mode(self, mock_asyncio_run, mock_of_cli, temp_config):
        """Test that default command starts interactive CLI."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent']):
                main()

        mock_of_cli.assert_called_once_with(dev_mode=False)
        mock_asyncio_run.assert_called_once()

    @patch('src.cli.cli.OpenFOAMCLI')
    @patch('asyncio.run')
    def test_dev_mode_interactive(self, mock_asyncio_run, mock_of_cli, temp_config):
        """Test that -dev flag enables dev mode in interactive CLI."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', '-dev']):
                main()

        mock_of_cli.assert_called_once_with(dev_mode=True)
        mock_asyncio_run.assert_called_once()

    def test_invalid_auth_command(self, capsys, temp_config):
        """Test handling of invalid auth subcommand."""
        from src.cli.cli import main

        with patch('src.config.CONFIG_FILE', str(temp_config)):
            with patch('sys.argv', ['df-agent', 'auth', 'invalid']):
                with pytest.raises(SystemExit):
                    main()