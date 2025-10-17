import pytest
import os
import tempfile
from unittest.mock import patch
from src.agents.tools.list_deepflame_utils import list_deepflame_utils

def test_list_deepflame_utils_success():
    """Test successful listing of DeepFlame utilities."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create mock bin directory with executables
        bin_dir = os.path.join(temp_dir, "bin")
        os.makedirs(bin_dir)

        # Create mock executables
        exe1 = os.path.join(bin_dir, "dfLowMachFoam")
        exe2 = os.path.join(bin_dir, "dfReactingFoam")
        with open(exe1, 'w') as f:
            f.write("#!/bin/bash\necho test")
        with open(exe2, 'w') as f:
            f.write("#!/bin/bash\necho test")
        os.chmod(exe1, 0o755)
        os.chmod(exe2, 0o755)

        # Create non-executable file
        non_exe = os.path.join(bin_dir, "readme.txt")
        with open(non_exe, 'w') as f:
            f.write("readme")

        with patch('src.agents.tools.list_deepflame_utils.load_config') as mock_config:
            mock_config.return_value = {
                'deepflame': {
                    'bins': [bin_dir]
                }
            }

            result = list_deepflame_utils()

            assert result['status'] == 'success'
            assert 'dfLowMachFoam' in result['utilities']
            assert 'dfReactingFoam' in result['utilities']
            assert 'readme.txt' not in result['utilities']
            assert result['metadata']['source'] == 'deepflame_bins'
            assert bin_dir in result['metadata']['bin_paths']

def test_list_deepflame_utils_missing_bin():
    """Test handling of missing bin directories."""
    with patch('src.agents.tools.list_deepflame_utils.load_config') as mock_config:
        mock_config.return_value = {
            'deepflame': {
                'bins': ['/nonexistent/bin']
            }
        }

        result = list_deepflame_utils()

        assert result['status'] == 'success'
        assert result['utilities'] == []
        assert len(result['metadata']['warnings']) == 1
        assert 'not found' in result['metadata']['warnings'][0]

def test_list_deepflame_utils_multiple_bins():
    """Test listing from multiple bin directories."""
    with tempfile.TemporaryDirectory() as temp_dir:
        bin1 = os.path.join(temp_dir, "bin1")
        bin2 = os.path.join(temp_dir, "bin2")
        os.makedirs(bin1)
        os.makedirs(bin2)

        # Executable in first bin
        exe1 = os.path.join(bin1, "dfLowMachFoam")
        with open(exe1, 'w') as f:
            f.write("#!/bin/bash\necho test")
        os.chmod(exe1, 0o755)

        # Executable in second bin
        exe2 = os.path.join(bin2, "dfReactingFoam")
        with open(exe2, 'w') as f:
            f.write("#!/bin/bash\necho test")
        os.chmod(exe2, 0o755)

        with patch('src.agents.tools.list_deepflame_utils.load_config') as mock_config:
            mock_config.return_value = {
                'deepflame': {
                    'bins': [bin1, bin2]
                }
            }

            result = list_deepflame_utils()

            assert result['status'] == 'success'
            assert 'dfLowMachFoam' in result['utilities']
            assert 'dfReactingFoam' in result['utilities']
            assert len(result['utilities']) == 2

def test_list_deepflame_utils_config_error():
    """Test handling of config loading errors."""
    with patch('src.agents.tools.list_deepflame_utils.load_config', side_effect=Exception("Config error")):
        result = list_deepflame_utils()

        assert result['status'] == 'error'
        assert 'Config error' in result['error_message']