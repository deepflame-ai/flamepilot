import pytest
import os
import tempfile
import subprocess
import sys
sys.path.insert(0, 'src')
from unittest.mock import patch
from dflagentic.agents.tools.deepflame_bash_tool import deepflame_bash

def test_deepflame_bash_valid_command():
    """Test executing a valid DeepFlame command."""
    with patch.dict(os.environ, {'DEEPFLAME_DIR': '/fake/deepflame'}):
        with patch('dflagentic.agents.tools.deepflame_bash_tool._get_deepflame_bins', return_value=['/fake/deepflame/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                        with patch('subprocess.run') as mock_run:
                            mock_run.return_value.returncode = 0
                            mock_run.return_value.stdout = "Success output"
                            mock_run.return_value.stderr = ""

                            result = deepflame_bash("dfReactingFoam", 120000, "Run combustion simulation")

                            assert result["status"] == "success"
                            assert "Success output" in result["output"]
                            assert result["metadata"]["exit"] == 0

def test_deepflame_bash_invalid_command():
    """Test rejecting a non-DeepFlame command."""
    with patch('dflagentic.agents.tools.deepflame_bash_tool._get_deepflame_bins', return_value=['/fake/bin']):
        with patch('dflagentic.agents.tools.deepflame_bash_tool.load_config') as mock_config:
            mock_config.return_value = {
                'openfoam': {'tutorials_path': '/opt/openfoam10/tutorials'},
                'deepflame': {'examples_path': '/fake/deepflame/examples'}
            }
            with patch('os.path.exists', return_value=False):
                result = deepflame_bash("ls", 120000, "List files")

                assert result["status"] == "error"
                assert "not a recognized DeepFlame utility" in result["error_message"]

def test_deepflame_bash_no_deepflame():
    """Test when DeepFlame is not detected."""
    with patch('dflagentic.agents.tools.deepflame_bash_tool._get_deepflame_bins', return_value=[]):
        result = deepflame_bash("dfReactingFoam", 120000, "")

        assert result["status"] == "error"
        assert "DeepFlame installation not detected" in result["error_message"]

def test_deepflame_bash_path_validation():
    """Test path containment validation."""
    external_path = "/tmp"
    with patch.dict(os.environ, {'DEEPFLAME_DIR': '/fake/deepflame'}):
        with patch('dflagentic.agents.tools.deepflame_bash_tool._get_deepflame_bins', return_value=['/fake/deepflame/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                        result = deepflame_bash(f"dfReactingFoam -case {external_path}", 120000, "")

                        assert result["status"] == "error"
                        assert "outside the project directory" in result["error_message"]

def test_deepflame_bash_timeout():
    """Test command timeout."""
    with patch.dict(os.environ, {'DEEPFLAME_DIR': '/fake/deepflame'}):
        with patch('dflagentic.agents.tools.deepflame_bash_tool._get_deepflame_bins', return_value=['/fake/deepflame/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                         with patch('subprocess.run', side_effect=subprocess.TimeoutExpired("timeout", 10)):
                             result = deepflame_bash("dfReactingFoam", 1000, "")

                             assert result["status"] == "error"
                             assert "timed out" in result["error_message"]

def test_deepflame_bash_error_output():
    """Test capturing stderr along with stdout."""
    with patch.dict(os.environ, {'DEEPFLAME_DIR': '/fake/deepflame'}):
        with patch('dflagentic.agents.tools.deepflame_bash_tool._get_deepflame_bins', return_value=['/fake/deepflame/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                        with patch('subprocess.run') as mock_run:
                            mock_run.return_value.returncode = 1
                            mock_run.return_value.stdout = "Standard output"
                            mock_run.return_value.stderr = "Error output"

                            result = deepflame_bash("dfReactingFoam", 120000, "")

                            assert result["status"] == "error"
                            assert "Standard output" in result["output"]
                            assert "Error output" in result["output"]
                            assert result["metadata"]["exit"] == 1

def test_deepflame_bash_output_truncation():
    """Test output truncation."""
    with patch.dict(os.environ, {'DEEPFLAME_DIR': '/fake/deepflame'}):
        with patch('dflagentic.agents.tools.deepflame_bash_tool._get_deepflame_bins', return_value=['/fake/deepflame/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                        with patch('subprocess.run') as mock_run:
                            long_output = "x" * 40000
                            mock_run.return_value.returncode = 0
                            mock_run.return_value.stdout = long_output
                            mock_run.return_value.stderr = ""

                            result = deepflame_bash("dfReactingFoam", 120000, "")

                            assert result["status"] == "success"
                            assert len(result["output"]) <= 30000 + len("\n\n(Output was truncated due to length limit)")
                            assert "truncated" in result["output"]
                            assert result["metadata"]["truncated"] is True

def test_get_deepflame_bins():
    """Test DeepFlame bin detection."""
    from dflagentic.agents.tools.deepflame_bash_tool import _get_deepflame_bins

    with patch.dict(os.environ, {'DEEPFLAME_DIR': '/opt/deepflame', 'DEEPFLAME_OPTIONS': 'linux64GccDPInt32Opt'}):
        with patch('os.path.exists', return_value=True):
            bins = _get_deepflame_bins()
            assert '/opt/deepflame/bin' in bins
            assert '/opt/deepflame/platforms/linux64GccDPInt32Opt/bin' in bins

def test_is_deepflame_command():
    """Test command validation."""
    from dflagentic.agents.tools.deepflame_bash_tool import _is_deepflame_command

    with patch('os.path.isfile', return_value=True), patch('os.access', return_value=True):
        assert _is_deepflame_command("dfReactingFoam", ["/fake/bin"])

    with patch('os.path.isfile', return_value=False):
        assert not _is_deepflame_command("invalidCmd", ["/fake/bin"])

    # Test compound commands with cd are allowed
    with patch('os.path.isfile', return_value=True), patch('os.access', return_value=True):
        assert _is_deepflame_command("cd /tmp && dfReactingFoam", ["/fake/bin"])
        assert _is_deepflame_command("cd case && dfLowMachFoam", ["/fake/bin"])

def test_deepflame_bash_compound_command():
    """Test executing compound command with cd and utility."""
    with patch.dict(os.environ, {'DEEPFLAME_DIR': '/fake/deepflame'}):
        with patch('dflagentic.agents.tools.deepflame_bash_tool._get_deepflame_bins', return_value=['/fake/deepflame/bin']):
            with patch('dflagentic.agents.tools.deepflame_bash_tool.load_config') as mock_config:
                mock_config.return_value = {
                    'openfoam': {
                        'tutorials_path': '/opt/openfoam10/tutorials',
                        'bashrc_path': '/opt/openfoam10/etc/bashrc'
                    },
                    'deepflame': {
                        'examples_path': '/fake/deepflame/examples',
                        'bashrc_path': '/fake/deepflame/bashrc'
                    }
                }
                with patch('os.path.exists') as mock_exists:
                    mock_exists.return_value = True
                    with patch('os.path.isfile', return_value=True):
                        with patch('os.access', return_value=True):
                            with patch('subprocess.run') as mock_run:
                                mock_run.return_value.returncode = 0
                                mock_run.return_value.stdout = ""
                                mock_run.return_value.stderr = ""

                                result = deepflame_bash("cd /opt/openfoam10/tutorials && dfReactingFoam", 120000, "Change directory and run solver")

                            assert result["status"] == "success"
                            # Verify the command was executed with proper sourcing
                            mock_run.assert_called_once()
                            call_args = mock_run.call_args
                            full_command = call_args[0][0]  # First positional argument
                            assert "cd /opt/openfoam10/tutorials" in full_command
