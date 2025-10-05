import pytest
import os
import tempfile
import yaml
from unittest.mock import patch
from src.config import load_config, DEFAULT_CONFIG

def test_load_config_default():
    """Test loading default config when file doesn't exist."""
    with patch('os.path.exists', return_value=False):
        config = load_config()
        assert config == DEFAULT_CONFIG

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
        with patch('src.config.CONFIG_FILE', temp_file):
            config = load_config()
            assert config['model']['provider'] == 'openai'
            assert config['model']['name'] == 'gpt-4'
            assert '/custom/bin' in config['openfoam']['bins']
            assert config['openfoam']['bashrc_path'] == '/custom/bashrc'
    finally:
        os.unlink(temp_file)

def test_load_config_env_override():
    """Test environment variable overrides."""
    with patch.dict(os.environ, {'MODEL_PROVIDER': 'anthropic', 'MODEL_NAME': 'claude'}):
        with patch('os.path.exists', return_value=False):
            config = load_config()
            assert config['model']['provider'] == 'anthropic'
            assert config['model']['name'] == 'claude'

def test_load_config_invalid_yaml():
    """Test handling of invalid YAML."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write("invalid: yaml: content: [\n")
        temp_file = f.name

    try:
        with patch('src.config.CONFIG_FILE', temp_file):
            config = load_config()
            # Should fall back to defaults
            assert config == DEFAULT_CONFIG
    finally:
        os.unlink(temp_file)

def test_load_config_missing_required():
    """Test validation of required fields."""
    invalid_config = {'model': {'provider': '', 'name': ''}}  # Empty required fields

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(invalid_config, f)
        temp_file = f.name

    try:
        with patch('src.config.CONFIG_FILE', temp_file):
            with pytest.raises(ValueError, match="model.provider is required"):
                load_config()
    finally:
        os.unlink(temp_file)

def test_load_config_merge():
    """Test merging file config with defaults."""
    partial_config = {
        'model': {
            'provider': 'test_provider',
            'name': 'test_name'
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(partial_config, f)
        temp_file = f.name

    try:
        with patch('src.config.CONFIG_FILE', temp_file):
            config = load_config()
            assert config['model']['provider'] == 'test_provider'
            assert config['model']['name'] == 'test_name'
            assert 'bins' in config['openfoam']
    finally:
        os.unlink(temp_file)