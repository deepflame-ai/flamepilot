import subprocess
import os
import pathlib
import shlex
from typing import Dict, Any, List

from config import load_config

MAX_OUTPUT_LENGTH = 30000
DEFAULT_TIMEOUT = 120000  # 2 minutes
MAX_TIMEOUT = 600000  # 10 minutes

def openfoam_bash(command: str, timeout: int, description: str) -> Dict[str, Any]:
    """Execute OpenFOAM utilities and basic directory navigation in a bash environment with OpenFOAM sourced.

    This tool validates that the command is a recognized OpenFOAM utility from configured bin directories
    or a basic directory navigation command (cd). Do not use for running arbitrary scripts or shell commands.

    Args:
        command: The OpenFOAM utility command to execute (e.g., "blockMesh", "icoFoam") or "cd" for directory navigation
        timeout: Timeout in milliseconds
        description: Clear, concise description of what this command does in 5-10 words

    Returns:
        Dict containing status, output, and metadata.
    """
    # Validate timeout
    timeout_ms = min(timeout, MAX_TIMEOUT)

    try:

        # Get OpenFOAM bin directories
        openfoam_bins = _get_openfoam_bins()
        if not openfoam_bins:
            return {
                'status': 'error',
                'error_message': 'OpenFOAM installation not detected'
            }

        config = load_config()

        # Validate command is an OpenFOAM utility
        if not _is_openfoam_command(command, openfoam_bins):
            return {
                'status': 'error',
                'error_message': 'Command is not a recognized OpenFOAM utility'
            }

        # Check path containment for arguments
        if not _validate_paths(command):
            return {
                'status': 'error',
                'error_message': 'Command references paths outside the project directory'
            }

        # Prepare the command with OpenFOAM sourcing
        foam_source = _get_foam_source_command()
        full_command = f"bash -c '{foam_source} && {command}'"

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

        # Determine status and provide enhanced error information
        if result.returncode == 0:
            status = 'success'
            return {
                'status': status,
                'output': combined_output,
                'metadata': {
                    'exit': result.returncode,
                    'description': description,
                    'truncated': len(result.stdout + result.stderr) > MAX_OUTPUT_LENGTH
                }
            }
        else:
            # Enhanced error handling for OpenFOAM commands
            error_info = _analyze_openfoam_error(command, result.returncode, combined_output)
            status = 'error'

            return {
                'status': status,
                'output': combined_output,
                'error_message': error_info['message'],
                'metadata': {
                    'exit': result.returncode,
                    'description': description,
                    'truncated': len(result.stdout + result.stderr) > MAX_OUTPUT_LENGTH,
                    'error_type': error_info['type'],
                    'suggestion': error_info['suggestion']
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

def _get_openfoam_bins() -> List[str]:
    """Get list of OpenFOAM bin directories."""
    config = load_config()
    bins = config['openfoam']['bins'].copy()

    # Check environment variables (overrides config)
    wm_project_dir = os.environ.get('WM_PROJECT_DIR')
    if wm_project_dir:
        bins.append(os.path.join(wm_project_dir, 'bin'))

        # Platform-specific bins
        wm_options = os.environ.get('WM_OPTIONS')
        if wm_options:
            platform_bin = os.path.join(wm_project_dir, 'platforms', wm_options, 'bin')
            if os.path.exists(platform_bin):
                bins.append(platform_bin)

    # Check FOAM environment variables
    foam_appbin = os.environ.get('FOAM_APPBIN')
    if foam_appbin:
        bins.append(foam_appbin)

    foam_user_appbin = os.environ.get('FOAM_USER_APPBIN')
    if foam_user_appbin:
        bins.append(foam_user_appbin)

    return list(set(bins))  # Remove duplicates

def _is_openfoam_command(command: str, bins: List[str]) -> bool:
    """Check if the command is an OpenFOAM utility or a special allowed command."""
    try:
        parts = shlex.split(command)
        if not parts:
            return False

        executable = parts[0]

        # Allow special commands
        if executable == "cd":
            return True

        # Check if executable exists in any OpenFOAM bin directory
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

def _analyze_openfoam_error(command: str, exit_code: int, output: str) -> Dict[str, str]:
    """Analyze OpenFOAM command errors and provide helpful information."""
    try:
        parts = shlex.split(command)
        if not parts:
            return {
                'type': 'unknown',
                'message': f'Command failed with exit code {exit_code}',
                'suggestion': 'Check command syntax and ensure OpenFOAM environment is properly sourced'
            }

        executable = parts[0]

        # Common OpenFOAM error patterns
        if 'blockMesh' in executable:
            if 'Cannot find file' in output or 'No such file' in output:
                return {
                    'type': 'missing_file',
                    'message': 'blockMesh failed: Cannot find blockMeshDict file',
                    'suggestion': 'Create constant/polyMesh/blockMeshDict with geometry definition, or check file path'
                }
            elif 'inconsistent' in output.lower() or 'error' in output.lower():
                return {
                    'type': 'geometry_error',
                    'message': 'blockMesh failed: Geometry definition error',
                    'suggestion': 'Check blockMeshDict for correct vertices, blocks, and boundary definitions'
                }

        elif 'checkMesh' in executable:
            if 'Cannot find file' in output:
                return {
                    'type': 'missing_mesh',
                    'message': 'checkMesh failed: No mesh found',
                    'suggestion': 'Generate mesh first with blockMesh or import existing mesh files'
                }
            elif 'Failed' in output:
                return {
                    'type': 'mesh_quality',
                    'message': 'checkMesh failed: Mesh quality issues detected',
                    'suggestion': 'Review mesh quality metrics, check for negative volumes or degenerate cells'
                }

        elif executable in ['simpleFoam', 'pimpleFoam', 'icoFoam', 'pisoFoam', 'reactingFoam']:
            if 'Cannot find file' in output or 'No such file' in output:
                return {
                    'type': 'missing_case_files',
                    'message': f'{executable} failed: Missing case files',
                    'suggestion': 'Ensure system/controlDict, constant/polyMesh/, and 0/ directory exist'
                }
            elif 'divergence' in output.lower() or 'nan' in output.lower():
                return {
                    'type': 'solver_divergence',
                    'message': f'{executable} failed: Solver divergence detected',
                    'suggestion': 'Check boundary conditions, initial conditions, and solver settings. Try reducing time step or improving relaxation'
                }
            elif 'max iterations' in output.lower():
                return {
                    'type': 'convergence_failure',
                    'message': f'{executable} failed: Convergence not reached',
                    'suggestion': 'Increase maximum iterations, adjust convergence criteria, or improve initial guess'
                }

        elif 'decomposePar' in executable:
            if 'cannot find' in output.lower():
                return {
                    'type': 'decomposition_error',
                    'message': 'decomposePar failed: Cannot find decomposition configuration',
                    'suggestion': 'Create system/decomposeParDict with decomposition method and number of processors'
                }

        elif 'reconstructPar' in executable:
            if 'cannot find' in output.lower():
                return {
                    'type': 'reconstruction_error',
                    'message': 'reconstructPar failed: Cannot find processor directories',
                    'suggestion': 'Ensure processor* directories exist from decomposePar run'
                }

        # Generic OpenFOAM errors
        if exit_code == 1:
            return {
                'type': 'general_error',
                'message': f'{executable} failed: General error (exit code 1)',
                'suggestion': 'Check OpenFOAM error messages above for specific issues'
            }
        elif exit_code == 127:
            return {
                'type': 'command_not_found',
                'message': f'Command not found: {executable}',
                'suggestion': 'Verify OpenFOAM installation and ensure environment is properly sourced'
            }
        elif exit_code == 139:
            return {
                'type': 'segmentation_fault',
                'message': f'{executable} crashed: Segmentation fault',
                'suggestion': 'Check for memory issues, invalid pointers, or corrupted input files'
            }

        # Default error
        return {
            'type': 'unknown_error',
            'message': f'{executable} failed with exit code {exit_code}',
            'suggestion': 'Review OpenFOAM output above for error details and check case setup'
        }

    except Exception:
        return {
            'type': 'analysis_error',
            'message': f'Error analyzing command failure: {command}',
            'suggestion': 'Check OpenFOAM output manually for error details'
        }

def _get_foam_source_command() -> str:
    """Get the command to source OpenFOAM environment."""
    config = load_config()
    bashrc_path = config['openfoam']['bashrc_path']
    if os.path.exists(bashrc_path):
        return f'source {bashrc_path}'

    # If bashrc not found, assume environment is already set
    return 'true'
