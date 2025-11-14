"""Configuration loading and management.

This module handles loading configuration from various sources and merging them.
"""

import os
import yaml
from typing import Dict, Any

CONFIG_FILE = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'config.yaml')

def load_config(config_file: str = None) -> Dict[str, Any]:
    """Load configuration from config.yaml, with env var overrides."""
    config_path = config_file or CONFIG_FILE

    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
            if not config:
                raise ValueError("Configuration file is empty")
    except yaml.YAMLError as e:
        raise ValueError(f"Error parsing config.yaml: {e}")
    except Exception as e:
        raise ValueError(f"Could not read config.yaml: {e}")

    # Override with environment variables
    _apply_env_overrides(config)

    # Validate config
    _validate_config(config)

    return config

def _apply_env_overrides(config: Dict[str, Any]) -> None:
    """Apply environment variable overrides."""
    # Model overrides
    if 'MODEL_PROVIDER' in os.environ:
        config.setdefault('model', {})['provider'] = os.environ['MODEL_PROVIDER']
    if 'MODEL_NAME' in os.environ:
        config.setdefault('model', {})['name'] = os.environ['MODEL_NAME']

    # OpenFOAM overrides
    if 'OPENFOAM_BINS' in os.environ:
        config.setdefault('openfoam', {})['bins'] = os.environ['OPENFOAM_BINS'].split(',')
    if 'OPENFOAM_BASHRC' in os.environ:
        config.setdefault('openfoam', {})['bashrc_path'] = os.environ['OPENFOAM_BASHRC']
    if 'OPENFOAM_TUTORIALS' in os.environ:
        config.setdefault('openfoam', {})['tutorials_path'] = os.environ['OPENFOAM_TUTORIALS']

    # DeepFlame overrides
    if 'DEEPFLAME_BINS' in os.environ:
        config.setdefault('deepflame', {})['bins'] = os.environ['DEEPFLAME_BINS'].split(',')
    if 'DEEPFLAME_BASHRC' in os.environ:
        config.setdefault('deepflame', {})['bashrc_path'] = os.environ['DEEPFLAME_BASHRC']
    if 'DEEPFLAME_EXAMPLES' in os.environ:
        config.setdefault('deepflame', {})['examples_path'] = os.environ['DEEPFLAME_EXAMPLES']

    # Tools overrides
    if 'TOOLS_TIMEOUT' in os.environ:
        config.setdefault('tools', {})['timeout'] = int(os.environ['TOOLS_TIMEOUT'])

def _validate_config(config: Dict[str, Any]) -> None:
    """Validate configuration values."""
    # Check required model fields
    model_config = config.get('model', {})
    if not model_config.get('provider'):
        raise ValueError("model.provider is required")
    if not model_config.get('name'):
        raise ValueError("model.name is required")

    # Check OpenFOAM bins exist (warn only)
    openfoam_config = config.get('openfoam', {})
    if 'bins' in openfoam_config:
        for bin_path in openfoam_config['bins']:
            if not os.path.exists(bin_path):
                print(f"Warning: OpenFOAM bin directory not found: {bin_path}")

    # Check OpenFOAM bashrc exists (warn only)
    if 'bashrc_path' in openfoam_config and not os.path.exists(openfoam_config['bashrc_path']):
        print(f"Warning: OpenFOAM bashrc not found: {openfoam_config['bashrc_path']}")

    # Check OpenFOAM tutorials exist (warn only)
    if 'tutorials_path' in openfoam_config and not os.path.exists(openfoam_config['tutorials_path']):
        print(f"Warning: OpenFOAM tutorials not found: {openfoam_config['tutorials_path']}")

    # Check DeepFlame bins exist (warn only)
    deepflame_config = config.get('deepflame', {})
    if 'bins' in deepflame_config:
        for bin_path in deepflame_config['bins']:
            if not os.path.exists(bin_path):
                print(f"Warning: DeepFlame bin directory not found: {bin_path}")

    # Check DeepFlame bashrc exists (warn only)
    if 'bashrc_path' in deepflame_config and not os.path.exists(deepflame_config['bashrc_path']):
        print(f"Warning: DeepFlame bashrc not found: {deepflame_config['bashrc_path']}")

    # Check DeepFlame examples exist (warn only)
    if 'examples_path' in deepflame_config and not os.path.exists(deepflame_config['examples_path']):
        print(f"Warning: DeepFlame examples not found: {deepflame_config['examples_path']}")

    # Check timeout is reasonable
    tools_config = config.get('tools', {})
    if 'timeout' in tools_config and tools_config['timeout'] <= 0:
        raise ValueError("tools.timeout must be positive")

def get_project_root() -> str:
    """Get the project root directory by finding project markers.

    Walks up the directory tree from the current working directory looking for
    project markers like pyproject.toml, setup.py, etc. Falls back to the
    package directory if no markers are found.

    Returns:
        Absolute path to the project root directory.
    """
    import pathlib

    # Project markers to look for (in order of preference)
    project_markers = [
        'pyproject.toml',
        'setup.py',
        'setup.cfg',
        'requirements.txt',
        'config.yaml',
        '.git',
        'README.md'
    ]

    current_dir = pathlib.Path.cwd()

    # Walk up the directory tree looking for project markers
    for parent in [current_dir] + list(current_dir.parents):
        for marker in project_markers:
            marker_path = parent / marker
            if marker_path.exists():
                return str(parent)

    # Fallback: use the package directory (where this module is located)
    # Go up from this module's location: src/dflagentic/config/loader.py -> src/dflagentic -> src -> project_root
    # But actually, we want the project root, not the src directory
    package_dir = pathlib.Path(__file__).parent.parent.parent.parent
    return str(package_dir)


__all__ = ["load_config", "get_project_root"]