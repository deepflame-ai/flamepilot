import pytest
import os
import tempfile
from unittest.mock import patch
from src.agents.tools.list_openfoam_utils import list_openfoam_utils

def test_list_openfoam_utils_success():
    """Test successful listing of OpenFOAM utilities."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create mock bin directory with executables
        bin_dir = os.path.join(temp_dir, "bin")
        os.makedirs(bin_dir)

        # Create mock executables
        exe1 = os.path.join(bin_dir, "blockMesh")
        exe2 = os.path.join(bin_dir, "icoFoam")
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

        with patch('src.agents.tools.list_openfoam_utils.load_config') as mock_config:
            mock_config.return_value = {
                'openfoam': {
                    'bins': [bin_dir]
                }
            }

            result = list_openfoam_utils()

            assert result['status'] == 'success'
            assert 'blockMesh' in result['utilities']
            assert 'icoFoam' in result['utilities']
            assert 'readme.txt' not in result['utilities']
            assert result['metadata']['source'] == 'openfoam_bins'
            assert bin_dir in result['metadata']['bin_paths']

def test_list_openfoam_utils_missing_bin():
    """Test handling of missing bin directories."""
    with patch('src.agents.tools.list_openfoam_utils.load_config') as mock_config:
        mock_config.return_value = {
            'openfoam': {
                'bins': ['/nonexistent/bin']
            }
        }

        result = list_openfoam_utils()

        assert result['status'] == 'success'
        assert result['utilities'] == []
        assert len(result['metadata']['warnings']) == 1
        assert 'not found' in result['metadata']['warnings'][0]

def test_list_openfoam_utils_multiple_bins():
    """Test listing from multiple bin directories."""
    with tempfile.TemporaryDirectory() as temp_dir:
        bin1 = os.path.join(temp_dir, "bin1")
        bin2 = os.path.join(temp_dir, "bin2")
        os.makedirs(bin1)
        os.makedirs(bin2)

        # Executable in first bin
        exe1 = os.path.join(bin1, "blockMesh")
        with open(exe1, 'w') as f:
            f.write("#!/bin/bash\necho test")
        os.chmod(exe1, 0o755)

        # Executable in second bin
        exe2 = os.path.join(bin2, "icoFoam")
        with open(exe2, 'w') as f:
            f.write("#!/bin/bash\necho test")
        os.chmod(exe2, 0o755)

        with patch('src.agents.tools.list_openfoam_utils.load_config') as mock_config:
            mock_config.return_value = {
                'openfoam': {
                    'bins': [bin1, bin2]
                }
            }

            result = list_openfoam_utils()

            assert result['status'] == 'success'
            assert 'blockMesh' in result['utilities']
            assert 'icoFoam' in result['utilities']
            assert len(result['utilities']) == 2

def test_list_openfoam_utils_config_error():
    """Test handling of config loading errors."""
    with patch('src.agents.tools.list_openfoam_utils.load_config', side_effect=Exception("Config error")):
        result = list_openfoam_utils()

        assert result['status'] == 'error'
        assert 'Config error' in result['error_message']