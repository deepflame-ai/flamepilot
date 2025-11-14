import subprocess
import os
import pathlib
import shlex
from typing import Dict, Any, List

from dflagentic.config import load_config
from dflagentic.agent_types.common import is_contained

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
            # Enhanced error handling for DeepFlame commands
            error_info = _analyze_deepflame_error(command, result.returncode, combined_output)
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

def _executable_in_bins(executable: str, bins: List[str]) -> bool:
    """Check if executable exists in any bin directory."""
    for bin_dir in bins:
        exe_path = os.path.join(bin_dir, executable)
        if os.path.isfile(exe_path) and os.access(exe_path, os.X_OK):
            return True
    return False

def _command_contains_bin_utility(command: str, bins: List[str]) -> bool:
    """Check if command contains any utility from bin directories."""
    try:
        # Split command by shell operators to find all executables
        # Handle common operators: &&, ||, ;, |
        operators = ['&&', '||', ';', '|']
        parts = [command]

        for op in operators:
            new_parts = []
            for part in parts:
                new_parts.extend(part.split(op))
            parts = new_parts

        # Clean up parts and check each potential executable
        for part in parts:
            part = part.strip()
            if not part:
                continue

            # Extract first token as potential executable
            try:
                tokens = shlex.split(part)
                if tokens:
                    potential_exe = tokens[0]
                    if _executable_in_bins(potential_exe, bins):
                        return True
            except Exception:
                continue

        return False
    except Exception:
        return False

def _is_deepflame_command(command: str, bins: List[str]) -> bool:
    """Check if the command is a DeepFlame utility or contains DeepFlame utilities in compound commands."""
    try:
        parts = shlex.split(command)
        if not parts:
            return False

        executable = parts[0]

        # Check if primary executable exists in any DeepFlame bin directory
        if _executable_in_bins(executable, bins):
            return True

        # Check if command contains any DeepFlame utility (for compound commands)
        if _command_contains_bin_utility(command, bins):
            return True

        return False
    except Exception:
        return False

def _validate_paths(command: str) -> bool:
    """Validate that file paths in command are within allowed zones."""
    try:
        config = load_config()

        allowed_roots = [
            pathlib.Path.cwd(),  # Current working directory
            pathlib.Path(config['openfoam']['tutorials_path']),  # OpenFOAM tutorials
            pathlib.Path(config['deepflame']['examples_path']),  # DeepFlame examples
        ]

        # Extract all paths from command
        paths = _extract_paths_from_command(command)

        for path in paths:
            try:
                absolute_path = pathlib.Path(path).resolve()
                # Check if path is contained within any allowed root
                if not any(is_contained(absolute_path, root) for root in allowed_roots):
                    return False
            except Exception:
                # Invalid path, reject
                return False

        return True
    except Exception:
        return False

def _extract_paths_from_command(command: str) -> List[str]:
    """Extract all file/directory paths from command arguments."""
    try:
        parts = shlex.split(command)
        paths = []

        for part in parts[1:]:  # Skip executable
            if not part.startswith('-'):  # Skip flags
                # Check if looks like a path
                if '/' in part or part in ['.', '..'] or not part.startswith('-'):
                    paths.append(part)

        return paths
    except Exception:
        return []

def _analyze_deepflame_error(command: str, exit_code: int, output: str) -> Dict[str, str]:
    """Analyze DeepFlame command errors and provide helpful information."""
    try:
        parts = shlex.split(command)
        if not parts:
            return {
                'type': 'unknown',
                'message': f'Command failed with exit code {exit_code}',
                'suggestion': 'Check command syntax and ensure DeepFlame environment is properly sourced'
            }

        executable = parts[0]

        # DeepFlame combustion solver errors
        if executable in ['dfLowMachFoam', 'dfSprayFoam', 'dfHighSpeedFoam', 'dfReactingFoam']:
            if 'Cannot find file' in output or 'No such file' in output:
                return {
                    'type': 'missing_case_files',
                    'message': f'{executable} failed: Missing case files',
                    'suggestion': 'Ensure system/controlDict, constant/chemistryProperties, constant/thermophysicalProperties, and combustion fields exist'
                }
            elif 'chemistry' in output.lower() and ('error' in output.lower() or 'failed' in output.lower()):
                return {
                    'type': 'chemistry_error',
                    'message': f'{executable} failed: Chemistry configuration error',
                    'suggestion': 'Check constant/chemistryProperties for valid Cantera mechanism and chemistry settings'
                }
            elif 'cantera' in output.lower() and ('error' in output.lower() or 'failed' in output.lower()):
                return {
                    'type': 'cantera_error',
                    'message': f'{executable} failed: Cantera integration error',
                    'suggestion': 'Verify Cantera installation, check mechanism file path, and ensure chemistryProperties is correctly configured'
                }
            elif 'divergence' in output.lower() or 'nan' in output.lower():
                return {
                    'type': 'solver_divergence',
                    'message': f'{executable} failed: Combustion solver divergence',
                    'suggestion': 'Check combustion boundary conditions, initial species concentrations, and temperature fields. Consider reducing CFL number'
                }
            elif 'flame' in output.lower() and ('extinct' in output.lower() or 'quench' in output.lower()):
                return {
                    'type': 'flame_extinction',
                    'message': f'{executable} failed: Flame extinction detected',
                    'suggestion': 'Check fuel/air ratio, flow conditions, and heat loss parameters that may cause flame quenching'
                }

        # DeepFlame utility errors
        elif executable in ['canteraToFoam', 'foamToCantera']:
            if 'cannot find' in output.lower() or 'no such file' in output.lower():
                return {
                    'type': 'missing_chemistry_file',
                    'message': f'{executable} failed: Cannot find chemistry input file',
                    'suggestion': 'Ensure Cantera mechanism file (.cti or .yaml) exists and path is correct in chemistryProperties'
                }
            elif 'format' in output.lower() and 'error' in output.lower():
                return {
                    'type': 'chemistry_format_error',
                    'message': f'{executable} failed: Chemistry file format error',
                    'suggestion': 'Check Cantera mechanism file format and ensure it contains required species and reactions'
                }

        elif executable == 'canteraMixture':
            if 'mixture' in output.lower() and ('error' in output.lower() or 'failed' in output.lower()):
                return {
                    'type': 'mixture_error',
                    'message': 'canteraMixture failed: Mixture definition error',
                    'suggestion': 'Check thermophysicalProperties for correct mixture composition and thermodynamic data'
                }

        elif executable == 'canteraThermos':
            if 'thermo' in output.lower() and ('error' in output.lower() or 'failed' in output.lower()):
                return {
                    'type': 'thermodynamics_error',
                    'message': 'canteraThermos failed: Thermodynamics calculation error',
                    'suggestion': 'Verify thermodynamic data in Cantera mechanism and check temperature ranges'
                }

        # Generic DeepFlame errors
        if exit_code == 1:
            return {
                'type': 'general_error',
                'message': f'{executable} failed: General error (exit code 1)',
                'suggestion': 'Check DeepFlame error messages above for specific combustion or chemistry issues'
            }
        elif exit_code == 127:
            return {
                'type': 'command_not_found',
                'message': f'Command not found: {executable}',
                'suggestion': 'Verify DeepFlame installation and ensure both OpenFOAM and DeepFlame environments are properly sourced'
            }
        elif exit_code == 139:
            return {
                'type': 'segmentation_fault',
                'message': f'{executable} crashed: Segmentation fault',
                'suggestion': 'Check for memory issues, chemistry configuration problems, or corrupted input files'
            }

        # Default error
        return {
            'type': 'unknown_error',
            'message': f'{executable} failed with exit code {exit_code}',
            'suggestion': 'Review DeepFlame output above for combustion-specific error details'
        }

    except Exception:
        return {
            'type': 'analysis_error',
            'message': f'Error analyzing command failure: {command}',
            'suggestion': 'Check DeepFlame output manually for combustion and chemistry error details'
        }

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
