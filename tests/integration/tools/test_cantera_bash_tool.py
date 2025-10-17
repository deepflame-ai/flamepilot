"""
Tests for Cantera support in bash_tool.py
"""

import pytest
import tempfile
import os
from unittest.mock import patch

from agents.tools.bash_tool import (
    bash,
    _validate_python_script,
    _extract_python_script_path,
    _check_cantera_available
)


class TestCanteraBashTool:
    """Test Cantera Python script execution in bash tool."""

    def test_extract_python_script_path(self):
        """Test extraction of script path from Python commands."""
        # Normal script execution
        assert _extract_python_script_path(['python', 'script.py']) == 'script.py'
        assert _extract_python_script_path(['python3', 'my_script.py']) == 'my_script.py'

        # With flags
        assert _extract_python_script_path(['python', '-u', 'script.py']) == 'script.py'
        assert _extract_python_script_path(['python3', '--version']) is None

        # No script
        assert _extract_python_script_path(['python']) is None

    def test_check_cantera_available(self):
        """Test Cantera availability check."""
        # This will return False in test environment without Cantera
        assert isinstance(_check_cantera_available(), bool)

    def test_validate_python_script_valid(self):
        """Test validation of valid Cantera script."""
        # Create a temporary valid script in project directory
        temp_script = os.path.join(os.getcwd(), 'test_temp_valid.py')
        with open(temp_script, 'w') as f:
            f.write("""
import cantera as ct

gas = ct.Solution('gri30.yaml')
gas.TP = 300, ct.one_atm
gas.set_equivalence_ratio(1.0, 'CH4', 'O2:1.0, N2:3.76')
gas.equilibrate('HP')
print(f"Temperature: {gas.T}")
""")

        try:
            # Mock Cantera as available
            with patch('agents.tools.bash_tool._check_cantera_available', return_value=True):
                result = _validate_python_script(temp_script)
                assert result['valid'] is True
        finally:
            if os.path.exists(temp_script):
                os.unlink(temp_script)

    def test_validate_python_script_no_cantera(self):
        """Test rejection of script without Cantera."""
        temp_script = os.path.join(os.getcwd(), 'test_temp_no_cantera.py')
        with open(temp_script, 'w') as f:
            f.write("print('Hello world')\n")

        try:
            with patch('agents.tools.bash_tool._check_cantera_available', return_value=True):
                result = _validate_python_script(temp_script)
                assert result['valid'] is False
                assert 'Cantera library' in result['error']
        finally:
            if os.path.exists(temp_script):
                os.unlink(temp_script)

    def test_validate_python_script_dangerous(self):
        """Test rejection of dangerous script."""
        temp_script = os.path.join(os.getcwd(), 'test_temp_dangerous.py')
        with open(temp_script, 'w') as f:
            f.write("""
import cantera as ct
import os
os.system('rm -rf /')
""")

        try:
            with patch('agents.tools.bash_tool._check_cantera_available', return_value=True):
                result = _validate_python_script(temp_script)
                assert result['valid'] is False
                assert 'dangerous operation' in result['error']
        finally:
            if os.path.exists(temp_script):
                os.unlink(temp_script)

    def test_validate_python_script_no_cantera_library(self):
        """Test rejection when Cantera is not available."""
        temp_script = os.path.join(os.getcwd(), 'test_temp_no_lib.py')
        with open(temp_script, 'w') as f:
            f.write("""
import cantera as ct
gas = ct.Solution('gri30.yaml')
print('Chemical calculation')
""")

        try:
            with patch('agents.tools.bash_tool._check_cantera_available', return_value=False):
                result = _validate_python_script(temp_script)
                assert result['valid'] is False
                assert 'Cantera library is not available' in result['error']
        finally:
            if os.path.exists(temp_script):
                os.unlink(temp_script)

    def test_bash_python_command_validation(self):
        """Test that bash tool validates Python commands correctly."""
        # Test with non-existent script
        result = bash('python nonexistent.py', 5000, 'Test non-existent script')
        assert result['status'] == 'error'
        assert 'Python script not found' in result['error_message']

        # Test with script outside project (create temp file outside project)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
import cantera as ct
print('Test')
""")
            outside_script = f.name

        try:
            with patch('agents.tools.bash_tool._check_cantera_available', return_value=True):
                result = bash(f'python {outside_script}', 5000, 'Test outside script')
                assert result['status'] == 'error'
                assert 'must be within project directory' in result['error_message']
        finally:
            os.unlink(outside_script)

    @patch('agents.tools.bash_tool._check_cantera_available', return_value=False)
    def test_bash_python_cantera_unavailable(self, mock_check):
        """Test that Python commands fail when Cantera is unavailable."""
        temp_script = os.path.join(os.getcwd(), 'test_temp_unavailable.py')
        with open(temp_script, 'w') as f:
            f.write("""
import cantera as ct
gas = ct.Solution('gri30.yaml')
""")

        try:
            result = bash(f'python {temp_script}', 5000, 'Test Cantera unavailable')
            assert result['status'] == 'error'
            assert 'Cantera library is not available' in result['error_message']
        finally:
            if os.path.exists(temp_script):
                os.unlink(temp_script)