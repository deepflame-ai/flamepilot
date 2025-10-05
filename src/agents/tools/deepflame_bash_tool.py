import subprocess
import os
import pathlib
import shlex
from typing import Dict, Any, List

from config import load_config

MAX_OUTPUT_LENGTH = 30000
DEFAULT_TIMEOUT = 120000  # 2 minutes
MAX_TIMEOUT = 600000  # 10 minutes

def deepflame_bash(command: str, timeout: int, description: str) -> Dict[str, Any]:
    """Execute DeepFlame utilities and basic directory navigation in a bash environment with OpenFOAM and DeepFlame sourced.

    This tool validates that the command is a recognized DeepFlame utility from configured bin directories
    or a basic directory navigation command (cd). Sources OpenFOAM environment first, then DeepFlame environment.

    Args:
        command: The DeepFlame utility command to execute (e.g., "dfLowMachFoam", "dfReactingFoam") or "cd" for directory navigation
        timeout: Timeout in milliseconds
        description: Clear, concise description of what this command does in 5-10 words

    Returns:
        Dict containing status, output, and metadata.
    """
    # Validate timeout
    timeout_ms = min(timeout, MAX_TIMEOUT)

    try:

        # Get DeepFlame bin directories
        deepflame_bins = _get_deepflame_bins()
        if not deepflame_bins:
            return {
                'status': 'error',
                'error_message': 'DeepFlame installation not detected'
            }

        config = load_config()

        # Validate command is a DeepFlame utility
        if not _is_deepflame_command(command, deepflame_bins):
            return {
                'status': 'error',
                'error_message': 'Command is not a recognized DeepFlame utility'
            }

        # Check path containment for arguments
        if not _validate_paths(command):
            return {
                'status': 'error',
                'error_message': 'Command references paths outside the project directory'
            }

        # Prepare the command with DeepFlame sourcing
        deepflame_source = _get_deepflame_source_command()
        full_command = f"bash -c '{deepflame_source} && {command}'"

        # Execute the command
        result = subprocess.run(
            full_command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout_ms / 1000,
            cwd=os.getcwd()
        )

        # Combine stdout and stderr for comprehensive output
        combined_output = result.stdout + result.stderr

        # Truncate if too long
        if len(combined_output) > MAX_OUTPUT_LENGTH:
            combined_output = combined_output[:MAX_OUTPUT_LENGTH] + "\n\n(Output was truncated due to length limit)"

        # Determine status based on exit code
        status = 'success' if result.returncode == 0 else 'error'

        return {
            'status': status,
            'output': combined_output,
            'metadata': {
                'exit': result.returncode,
                'description': description,
                'truncated': len(result.stdout + result.stderr) > MAX_OUTPUT_LENGTH
            }
        }

    except subprocess.TimeoutExpired:
        return {
            'status': 'error',
            'error_message': f'Command timed out after {timeout_ms}ms',
            'metadata': {'description': description}
        }
    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Error executing command: {str(e)}',
            'metadata': {'description': description}
        }

def _get_deepflame_bins() -> List[str]:
    """Get list of DeepFlame bin directories."""
    config = load_config()
    bins = config['deepflame']['bins'].copy()

    # Check environment variables (overrides config)
    deepflame_dir = os.environ.get('DEEPFLAME_DIR')
    if deepflame_dir:
        bins.append(os.path.join(deepflame_dir, 'bin'))

        # Platform-specific bins
        deepflame_options = os.environ.get('DEEPFLAME_OPTIONS')
        if deepflame_options:
            platform_bin = os.path.join(deepflame_dir, 'platforms', deepflame_options, 'bin')
            if os.path.exists(platform_bin):
                bins.append(platform_bin)

    # Check DEEPFLAME environment variables
    deepflame_appbin = os.environ.get('DEEPFLAME_APPBIN')
    if deepflame_appbin:
        bins.append(deepflame_appbin)

    deepflame_user_appbin = os.environ.get('DEEPFLAME_USER_APPBIN')
    if deepflame_user_appbin:
        bins.append(deepflame_user_appbin)

    return list(set(bins))  # Remove duplicates

def _is_deepflame_command(command: str, bins: List[str]) -> bool:
    """Check if the command is a DeepFlame utility or a special allowed command."""
    try:
        parts = shlex.split(command)
        if not parts:
            return False

        executable = parts[0]

        # Allow special commands
        if executable == "cd":
            return True

        # Check if executable exists in any DeepFlame bin directory
        for bin_dir in bins:
            exe_path = os.path.join(bin_dir, executable)
            if os.path.isfile(exe_path) and os.access(exe_path, os.X_OK):
                return True

        return False
    except Exception:
        return False

def _validate_paths(command: str) -> bool:
    """Validate that file paths in command are within project directory."""
    try:
        parts = shlex.split(command)
        project_root = pathlib.Path.cwd()

        # Special handling for cd command - allow navigation to any directory
        if parts and parts[0] == "cd":
            return True

        for part in parts[1:]:  # Skip the command itself
            if not part.startswith('-'):  # Skip flags
                # Try to resolve as path
                try:
                    path = pathlib.Path(part).resolve()
                    if path.exists() and not _is_contained(path, project_root):
                        return False
                except Exception:
                    # Not a valid path, skip
                    pass

        return True
    except Exception:
        return False

def _is_contained(target: pathlib.Path, container: pathlib.Path) -> bool:
    """Check if target path is within container path."""
    try:
        target.relative_to(container)
        return True
    except ValueError:
        return False

def _get_deepflame_source_command() -> str:
    """Get the command to source OpenFOAM and DeepFlame environments."""
    config = load_config()
    openfoam_bashrc = config['openfoam']['bashrc_path']
    deepflame_bashrc = config['deepflame']['bashrc_path']

    sources = []
    if os.path.exists(openfoam_bashrc):
        sources.append(f'source {openfoam_bashrc}')
    if os.path.exists(deepflame_bashrc):
        sources.append(f'source {deepflame_bashrc}')

    if sources:
        return ' && '.join(sources)

    # If no bashrc found, assume environment is already set
    return 'true'
