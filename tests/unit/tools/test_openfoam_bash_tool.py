import pytest
import os
import tempfile
import subprocess
import sys
sys.path.insert(0, 'src')
from unittest.mock import patch
from dflagentic.agents.tools.openfoam_bash_tool import openfoam_bash

def test_openfoam_bash_valid_command():
    """Test executing a valid OpenFOAM command."""
    with patch.dict(os.environ, {'WM_PROJECT_DIR': '/fake/openfoam'}):
        with patch('dflagentic.agents.tools.openfoam_bash_tool._get_openfoam_bins', return_value=['/fake/openfoam/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                         with patch('subprocess.run') as mock_run:
                             mock_run.return_value.returncode = 0
                             mock_run.return_value.stdout = "Success output"
                             mock_run.return_value.stderr = ""

                             result = openfoam_bash("blockMesh", 120000, "Generate mesh")

                             assert result["status"] == "success"
                             assert "Success output" in result["output"]
                             assert result["metadata"]["exit"] == 0

def test_openfoam_bash_invalid_command():
    """Test rejecting a non-OpenFOAM command."""
    with patch('dflagentic.agents.tools.openfoam_bash_tool._get_openfoam_bins', return_value=['/fake/bin']):
        with patch('dflagentic.agents.tools.openfoam_bash_tool.load_config') as mock_config:
            mock_config.return_value = {
                'openfoam': {'tutorials_path': '/opt/openfoam10/tutorials'},
                'deepflame': {'examples_path': '/fake/deepflame/examples'}
            }
            with patch('os.path.exists', return_value=False):
                result = openfoam_bash("ls", 120000, "List files")

                assert result["status"] == "error"
                assert "not a recognized OpenFOAM utility" in result["error_message"]

def test_openfoam_bash_no_openfoam():
    """Test when OpenFOAM is not detected."""
    with patch('dflagentic.agents.tools.openfoam_bash_tool._get_openfoam_bins', return_value=[]):
        result = openfoam_bash("blockMesh", 120000, "")

        assert result["status"] == "error"
        assert "OpenFOAM installation not detected" in result["error_message"]

def test_openfoam_bash_path_validation():
    """Test path containment validation."""
    external_path = "/tmp"
    with patch.dict(os.environ, {'WM_PROJECT_DIR': '/fake/openfoam'}):
        with patch('dflagentic.agents.tools.openfoam_bash_tool._get_openfoam_bins', return_value=['/fake/openfoam/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                        result = openfoam_bash(f"blockMesh -case {external_path}", 120000, "")

                        assert result["status"] == "error"
                        assert "outside the project directory" in result["error_message"]

def test_openfoam_bash_timeout():
    """Test command timeout."""
    with patch.dict(os.environ, {'WM_PROJECT_DIR': '/fake/openfoam'}):
        with patch('dflagentic.agents.tools.openfoam_bash_tool._get_openfoam_bins', return_value=['/fake/openfoam/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                         with patch('subprocess.run', side_effect=subprocess.TimeoutExpired("timeout", 10)):
                             result = openfoam_bash("blockMesh", 1000, "")

                             assert result["status"] == "error"
                             assert "timed out" in result["error_message"]

def test_openfoam_bash_error_output():
    """Test capturing stderr along with stdout."""
    with patch.dict(os.environ, {'WM_PROJECT_DIR': '/fake/openfoam'}):
        with patch('dflagentic.agents.tools.openfoam_bash_tool._get_openfoam_bins', return_value=['/fake/openfoam/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                        with patch('subprocess.run') as mock_run:
                            mock_run.return_value.returncode = 1
                            mock_run.return_value.stdout = "Standard output"
                            mock_run.return_value.stderr = "Error output"

                            result = openfoam_bash("icoFoam", 120000, "")

                            assert result["status"] == "error"
                            assert "Standard output" in result["output"]
                            assert "Error output" in result["output"]
                            assert result["metadata"]["exit"] == 1

def test_openfoam_bash_output_truncation():
    """Test output truncation."""
    with patch.dict(os.environ, {'WM_PROJECT_DIR': '/fake/openfoam'}):
        with patch('dflagentic.agents.tools.openfoam_bash_tool._get_openfoam_bins', return_value=['/fake/openfoam/bin']):
            with patch('os.path.exists', return_value=True):
                with patch('os.path.isfile', return_value=True):
                    with patch('os.access', return_value=True):
                        with patch('subprocess.run') as mock_run:
                            long_output = "x" * 40000
                            mock_run.return_value.returncode = 0
                            mock_run.return_value.stdout = long_output
                            mock_run.return_value.stderr = ""

                            result = openfoam_bash("blockMesh", 120000, "")

                            assert result["status"] == "success"
                            assert len(result["output"]) <= 30000 + len("\n\n(Output was truncated due to length limit)")
                            assert "truncated" in result["output"]
                            assert result["metadata"]["truncated"] is True

def test_get_openfoam_bins():
    """Test OpenFOAM bin detection."""
    from dflagentic.agents.tools.openfoam_bash_tool import _get_openfoam_bins

    with patch.dict(os.environ, {'WM_PROJECT_DIR': '/opt/openfoam', 'WM_OPTIONS': 'linux64GccDPInt32Opt'}):
        with patch('os.path.exists', return_value=True):
            bins = _get_openfoam_bins()
            assert '/opt/openfoam/bin' in bins
            assert '/opt/openfoam/platforms/linux64GccDPInt32Opt/bin' in bins

def test_is_openfoam_command():
    """Test command validation."""
    from dflagentic.agents.tools.openfoam_bash_tool import _is_openfoam_command

    with patch('os.path.isfile', return_value=True), patch('os.access', return_value=True):
        assert _is_openfoam_command("blockMesh", ["/fake/bin"])

    with patch('os.path.isfile', return_value=False):
        assert not _is_openfoam_command("invalidCmd", ["/fake/bin"])

    # Test compound commands with cd are allowed
    with patch('os.path.isfile', return_value=True), patch('os.access', return_value=True):
        assert _is_openfoam_command("cd /tmp && blockMesh", ["/fake/bin"])
        assert _is_openfoam_command("cd case && simpleFoam", ["/fake/bin"])

def test_openfoam_bash_compound_command():
    """Test executing compound command with cd and utility."""
    with patch.dict(os.environ, {'WM_PROJECT_DIR': '/fake/openfoam'}):
        with patch('dflagentic.agents.tools.openfoam_bash_tool._get_openfoam_bins', return_value=['/fake/openfoam/bin']):
            with patch('dflagentic.agents.tools.openfoam_bash_tool.load_config') as mock_config:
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

                                result = openfoam_bash("cd /opt/openfoam10/tutorials && blockMesh", 120000, "Change directory and run utility")

                                assert result["status"] == "success"
                            # Verify the command was executed with proper sourcing
                            mock_run.assert_called_once()
                            call_args = mock_run.call_args
                            full_command = call_args[0][0]  # First positional argument
                            assert "cd /opt/openfoam10/tutorials" in full_command
