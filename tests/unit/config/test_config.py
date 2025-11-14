import pytest
import os
import tempfile
import yaml
from unittest.mock import patch
from src.dflagentic.config import load_config, get_project_root

def test_load_config_default():
    """Test loading config when file doesn't exist."""
    with patch('os.path.exists', return_value=False):
        with pytest.raises(FileNotFoundError, match="Configuration file not found"):
            load_config()

def test_load_config_from_file():
    """Test loading config from YAML file."""
    test_config = {
        'model': {
            'provider': 'openai',
            'name': 'gpt-4'
        },
        'openfoam': {
            'bins': ['/custom/bin'],
            'bashrc_path': '/custom/bashrc'
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(test_config, f)
        temp_file = f.name

    try:
        config = load_config(config_file=temp_file)
        assert config['model']['provider'] == 'openai'
        assert config['model']['name'] == 'gpt-4'
        assert '/custom/bin' in config['openfoam']['bins']
        assert config['openfoam']['bashrc_path'] == '/custom/bashrc'
    finally:
        os.unlink(temp_file)

def test_load_config_env_override():
    """Test environment variable overrides."""
    # Create a minimal config file
    base_config = {
        'model': {
            'provider': 'openai',
            'name': 'gpt-4'
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(base_config, f)
        temp_file = f.name

    try:
        with patch.dict(os.environ, {'MODEL_PROVIDER': 'anthropic', 'MODEL_NAME': 'claude'}):
            config = load_config(config_file=temp_file)
            assert config['model']['provider'] == 'anthropic'
            assert config['model']['name'] == 'claude'
    finally:
        os.unlink(temp_file)

def test_load_config_invalid_yaml():
    """Test handling of invalid YAML."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write("invalid: yaml: content: [\n")
        temp_file = f.name

    try:
        with pytest.raises(ValueError, match="Error parsing config.yaml"):
            load_config(config_file=temp_file)
    finally:
        os.unlink(temp_file)

def test_load_config_missing_required():
    """Test validation of required fields."""
    invalid_config = {'model': {'provider': '', 'name': ''}}  # Empty required fields

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(invalid_config, f)
        temp_file = f.name

    try:
        with pytest.raises(ValueError, match="model.provider is required"):
            load_config(config_file=temp_file)
    finally:
        os.unlink(temp_file)

def test_load_config_merge():
    """Test loading partial config."""
    partial_config = {
        'model': {
            'provider': 'test_provider',
            'name': 'test_name'
        },
        'openfoam': {
            'bins': ['/test/bin']
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(partial_config, f)
        temp_file = f.name

    try:
        config = load_config(config_file=temp_file)
        assert config['model']['provider'] == 'test_provider'
        assert config['model']['name'] == 'test_name'
        assert 'bins' in config['openfoam']
    finally:
        os.unlink(temp_file)


def test_get_project_root():
    """Test project root detection."""
    import pathlib
    import tempfile

    # Test from current directory (should find pyproject.toml)
    root = get_project_root()
    assert pathlib.Path(root).exists()
    assert (pathlib.Path(root) / 'pyproject.toml').exists()

    # Test from subdirectory
    with tempfile.TemporaryDirectory() as temp_dir:
        subdir = pathlib.Path(temp_dir) / 'subdir'
        subdir.mkdir()

        # Change to subdirectory and test
        original_cwd = pathlib.Path.cwd()
        try:
            os.chdir(str(subdir))
            # Should still find the project root
            root_from_subdir = get_project_root()
            assert pathlib.Path(root_from_subdir).exists()
            assert (pathlib.Path(root_from_subdir) / 'pyproject.toml').exists()
        finally:
            os.chdir(str(original_cwd))