"""Configuration loading and management.

This module handles loading configuration from various sources and merging them.
"""

import os
import yaml
from typing import Dict, Any

CONFIG_FILE = os.path.join(os.path.dirname(__file__), '..', '..', 'config.yaml')

DEFAULT_CONFIG = {
    'model': {
        'provider': 'deepseek',
        'name': 'deepseek-chat'
    },
    'openfoam': {
        'bins': [
            '/opt/openfoam/bin',
            '/usr/lib/openfoam/bin',
            '/usr/local/openfoam/bin'
        ],
        'bashrc_path': '/opt/openfoam/etc/bashrc'
    },
    'deepflame': {
        'bins': [
            '/opt/deepflame/bin',
            '/usr/lib/deepflame/bin',
            '/usr/local/deepflame/bin'
        ],
        'bashrc_path': '/opt/deepflame/etc/bashrc'
    },
    'tools': {
        'timeout': 120000
    },
    'cli': {
        'streaming': {
            'enable_response_streaming': True,
            'chunk_display_delay': 0.0,
            'enable_deduplication': True,
            'deduplication_method': 'hash'
        }
    }
}

def load_config() -> Dict[str, Any]:
    """Load configuration from config.yaml, with env var overrides."""
    config = DEFAULT_CONFIG.copy()

    # Load from file if exists
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                file_config = yaml.safe_load(f)
                if file_config:
                    _merge_config(config, file_config)
        except yaml.YAMLError as e:
            print(f"Warning: Error loading config.yaml: {e}. Using defaults.")
        except Exception as e:
            print(f"Warning: Could not read config.yaml: {e}. Using defaults.")

    # Override with environment variables
    _apply_env_overrides(config)

    # Validate config
    _validate_config(config)

    return config

def _merge_config(base: Dict[str, Any], override: Dict[str, Any]) -> None:
    """Recursively merge override into base."""
    for key, value in override.items():
        if isinstance(value, dict) and key in base and isinstance(base[key], dict):
            _merge_config(base[key], value)
        else:
            base[key] = value

def _apply_env_overrides(config: Dict[str, Any]) -> None:
    """Apply environment variable overrides."""
    # Model overrides
    if 'MODEL_PROVIDER' in os.environ:
        config['model']['provider'] = os.environ['MODEL_PROVIDER']
    if 'MODEL_NAME' in os.environ:
        config['model']['name'] = os.environ['MODEL_NAME']

    # OpenFOAM overrides
    if 'OPENFOAM_BINS' in os.environ:
        config['openfoam']['bins'] = os.environ['OPENFOAM_BINS'].split(',')
    if 'OPENFOAM_BASHRC' in os.environ:
        config['openfoam']['bashrc_path'] = os.environ['OPENFOAM_BASHRC']

    # DeepFlame overrides
    if 'DEEPFLAME_BINS' in os.environ:
        config['deepflame']['bins'] = os.environ['DEEPFLAME_BINS'].split(',')
    if 'DEEPFLAME_BASHRC' in os.environ:
        config['deepflame']['bashrc_path'] = os.environ['DEEPFLAME_BASHRC']

    # Tools overrides
    if 'TOOLS_TIMEOUT' in os.environ:
        config['tools']['timeout'] = int(os.environ['TOOLS_TIMEOUT'])

def _validate_config(config: Dict[str, Any]) -> None:
    """Validate configuration values."""
    # Check required model fields
    if not config['model'].get('provider'):
        raise ValueError("model.provider is required")
    if not config['model'].get('name'):
        raise ValueError("model.name is required")

    # Check OpenFOAM bins exist (warn only)
    for bin_path in config['openfoam']['bins']:
        if not os.path.exists(bin_path):
            print(f"Warning: OpenFOAM bin directory not found: {bin_path}")

    # Check OpenFOAM bashrc exists (warn only)
    if not os.path.exists(config['openfoam']['bashrc_path']):
        print(f"Warning: OpenFOAM bashrc not found: {config['openfoam']['bashrc_path']}")

    # Check DeepFlame bins exist (warn only)
    for bin_path in config['deepflame']['bins']:
        if not os.path.exists(bin_path):
            print(f"Warning: DeepFlame bin directory not found: {bin_path}")

    # Check DeepFlame bashrc exists (warn only)
    if not os.path.exists(config['deepflame']['bashrc_path']):
        print(f"Warning: DeepFlame bashrc not found: {config['deepflame']['bashrc_path']}")

    # Check timeout is reasonable
    if config['tools']['timeout'] <= 0:
        raise ValueError("tools.timeout must be positive")

__all__ = ["load_config"]