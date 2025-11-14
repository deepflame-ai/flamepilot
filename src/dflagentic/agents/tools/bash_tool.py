import subprocess
import os
import pathlib
import shlex
import logging
from typing import Dict, Any, List, Optional, Tuple

from dflagentic.config import load_config, get_project_root
from dflagentic.agent_types.common import is_contained

MAX_OUTPUT_LENGTH = 30000
DEFAULT_TIMEOUT = 120000  # 2 minutes
MAX_TIMEOUT = 600000  # 10 minutes

# Whitelist of allowed commands (read-only + Python with Cantera + limited write operations)
ALLOWED_COMMANDS = {
    'find', 'ls', 'll', 'pwd', 'head', 'tail', 'wc', 'file', 'stat', 'du', 'tree',
    'python', 'python3',  # Added for Cantera chemical calculations
    'realpath',  # Added for path resolution
    'cp',        # Added for case template copying (working directory only)
    'mkdir',     # Added for case directory creation (working directory only)
}

def bash(command: str, timeout: int, description: str, require_absolute_paths: Optional[bool] = None) -> Dict[str, Any]:
    """Execute safe bash commands for file system exploration and Python chemical calculations.

    Allows whitelisted read-only commands and Python scripts with Cantera for CFD initial conditions.
    All file paths are validated to stay within the project directory.
    Python scripts must import Cantera and perform chemical calculations.
    By default, absolute paths are required for file references.

    Args:
        command: The bash command to execute (must be whitelisted)
        timeout: Timeout in milliseconds
        description: Clear, concise description of what this command does in 5-10 words
        require_absolute_paths: Override config setting for absolute path requirement

    Returns:
        Dict containing status, output, and metadata.
    """
    # Validate timeout
    timeout_ms = min(timeout or DEFAULT_TIMEOUT, MAX_TIMEOUT)

    # Load configuration for absolute path requirement
    config = load_config()
    enforce_absolute = require_absolute_paths if require_absolute_paths is not None else config.get('tools', {}).get('require_absolute_paths', True)

    try:
        # Parse and validate command
        validation_result = _validate_command(command, enforce_absolute)
        if not validation_result['valid']:
            return {
                'status': 'error',
                'error_message': validation_result['error'],
                'metadata': {'description': description}
            }

        # Preprocess command to convert skills/ paths to absolute paths
        processed_command = _preprocess_command(command)

        # Extract executable for logging
        try:
            parts = shlex.split(processed_command)
            executable = parts[0] if parts else 'unknown'
        except Exception:
            executable = 'unknown'

        # Execute the command
        result = subprocess.run(
            processed_command,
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

        # Log successful write operations
        if status == 'success' and executable in ['cp', 'mkdir']:
            logging.info(f"Successfully executed write operation: {command}")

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

def _preprocess_command(command: str) -> str:
    """Preprocess command to convert skills/ paths to absolute paths."""
    try:
        parts = shlex.split(command)
        project_root = get_project_root()

        processed_parts = []
        for part in parts:
            if part.startswith('skills/'):
                # Convert skills/ path to absolute path
                absolute_path = str(pathlib.Path(project_root) / part)
                processed_parts.append(shlex.quote(absolute_path))
            else:
                processed_parts.append(part)

        return ' '.join(processed_parts)
    except Exception:
        # If preprocessing fails, return original command
        return command

def _extract_inline_python_code(parts: List[str]) -> Optional[str]:
    """Extract inline Python code from command arguments after -c flag."""
    i = 1  # Skip the python/python3 command
    while i < len(parts):
        part = parts[i]
        if part == '-c':
            # Inline Python code follows -c flag
            if i + 1 < len(parts):
                return parts[i + 1]
            else:
                return None  # -c flag but no code provided
        i += 1
    return None

# Working directory containment utilities
def _get_agent_working_directory() -> str:
    """Get the working directory where agent was invoked."""
    working_dir = os.environ.get('AGENT_WORKING_DIR')
    if not working_dir:
        # Fallback to current directory (should not happen in normal operation)
        working_dir = os.getcwd()
    return working_dir

def _is_within_working_directory(path: str) -> bool:
    """Check if path is within agent's working directory."""
    working_dir = _get_agent_working_directory()
    absolute_path = os.path.abspath(path)
    return absolute_path.startswith(working_dir)

def _validate_write_operation(command: str) -> Dict[str, Any]:
    """Validate that write operations are contained to working directory."""

    working_dir = _get_agent_working_directory()

    # Extract all output/destination paths from command
    output_paths = _extract_output_paths(command)

    for path in output_paths:
        absolute_path = os.path.abspath(path)

        # PRIMARY SECURITY CHECK: Must be within working directory
        if not absolute_path.startswith(working_dir):
            return {
                'valid': False,
                'error': f'Write operation outside working directory not allowed. '
                        f'Working directory: {working_dir}, Target: {path}'
            }

        # SECONDARY SAFETY: Prevent writing to problematic locations
        if _is_problematic_path(absolute_path):
            return {
                'valid': False,
                'error': f'Cannot write to protected path: {path}'
            }

    return {'valid': True}

def _is_problematic_path(absolute_path: str) -> bool:
    """Check for paths that should not be written to."""
    path_parts = absolute_path.split(os.sep)

    # Block hidden directories (except specific allowed ones)
    if any(part.startswith('.') and part not in ['.deepflame_cases'] for part in path_parts):
        return True

    # Block system directories
    system_dirs = ['bin', 'sbin', 'etc', 'var', 'usr', 'sys', 'proc', 'dev']
    if any(part in system_dirs for part in path_parts):
        return True

    return False

def _extract_output_paths(command: str) -> List[str]:
    """Extract paths that will be written to from command."""
    parts = shlex.split(command)
    executable = parts[0]

    if executable == 'cp':
        # For cp: last argument is destination
        return [parts[-1]]
    elif executable == 'mkdir':
        # For mkdir: all arguments are target directories
        return parts[1:]

    return []

def _validate_command(command: str, enforce_absolute: bool = True) -> Dict[str, Any]:
    """Validate that the command is safe and allowed."""
    try:
        parts = shlex.split(command)
        if not parts:
            return {'valid': False, 'error': 'Empty command'}

        executable = parts[0]

        # Check if command is in whitelist
        if executable not in ALLOWED_COMMANDS:
            return {
                'valid': False,
                'error': f'Command "{executable}" is not allowed. Only read-only commands are permitted: {", ".join(sorted(ALLOWED_COMMANDS))}'
            }

        # Special validation for Python commands
        if executable in ['python', 'python3']:
            script_path = _extract_python_script_path(parts)
            if script_path:
                if script_path == '__INLINE_PYTHON__':
                    # Extract inline code after -c flag
                    inline_code = _extract_inline_python_code(parts)
                    if inline_code:
                        inline_validation = _validate_inline_python(inline_code)
                        if not inline_validation['valid']:
                            return inline_validation
                else:
                    # Validate script file
                    script_validation = _validate_python_script(script_path)
                    if not script_validation['valid']:
                        return script_validation

        # Special handling for realpath command
        if executable == 'realpath':
            return _validate_realpath_command(parts)

        # Special validation for write commands
        if executable == 'cp':
            cp_validation = _validate_cp_command(parts)
            if not cp_validation['valid']:
                return cp_validation
        elif executable == 'mkdir':
            mkdir_validation = _validate_mkdir_command(parts)
            if not mkdir_validation['valid']:
                return mkdir_validation

        # Validate absolute paths if required
        if enforce_absolute and executable not in ['python', 'python3', 'realpath']:
            absolute_validation = _validate_absolute_paths(command)
            if not absolute_validation['valid']:
                return absolute_validation

        # Validate paths in arguments (skip for Python as we already validated script)
        if executable not in ['python', 'python3']:
            if not _validate_paths(command):
                return {
                    'valid': False,
                    'error': 'Command references paths outside the project directory'
                }

        return {'valid': True}

    except Exception as e:
        return {'valid': False, 'error': f'Command parsing error: {str(e)}'}

def _validate_paths(command: str) -> bool:
    """Validate that file paths in command are within project directory."""
    try:
        parts = shlex.split(command)
        project_root = pathlib.Path(get_project_root())

        for part in parts[1:]:  # Skip the command itself
            if part.startswith('-'):  # Skip flags
                continue

            # Special handling for skills/ paths - allow them
            if part.startswith('skills/'):
                continue

            # Try to resolve as path
            try:
                path = pathlib.Path(part).resolve()
                if path.exists() and not is_contained(path, project_root):
                    return False
            except Exception:
                # Not a valid path, skip
                pass

        return True
    except Exception:
        return False

def _validate_realpath_command(parts: List[str]) -> Dict[str, Any]:
    """Validate realpath command arguments."""
    if len(parts) < 2:
        return {'valid': False, 'error': 'realpath command requires a path argument'}

    path_arg = parts[1]  # realpath takes one path argument
    try:
        path = pathlib.Path(path_arg).resolve()
        project_root = pathlib.Path(get_project_root())

        if not is_contained(path, project_root):
            return {
                'valid': False,
                'error': f'Path outside project directory: {path}'
            }

        return {'valid': True}
    except Exception as e:
        return {'valid': False, 'error': f'Invalid path for realpath: {str(e)}'}

def _validate_cp_command(parts: List[str]) -> Dict[str, Any]:
    """Validate cp command with working directory restrictions."""

    if len(parts) < 3:
        return {'valid': False, 'error': 'cp requires source and destination'}

    # Parse arguments (handle flags)
    source, dest = _parse_cp_arguments(parts)

    if source is None or dest is None:
        return {'valid': False, 'error': 'Could not parse cp source and destination'}

    # Source validation: can read from anywhere (including project templates)
    # No restrictions on source - agent can copy from project assets

    # Destination validation: MUST be in working directory
    if not _is_within_working_directory(dest):
        working_dir = _get_agent_working_directory()
        logging.warning(f"Blocked cp operation outside working directory. Source: {source}, Dest: {dest}, Working dir: {working_dir}")
        return {
            'valid': False,
            'error': f'cp destination must be within working directory ({working_dir}): {dest}'
        }

    # Content safety: prevent copying dangerous files
    if _is_dangerous_file(source):
        logging.warning(f"Blocked copying dangerous file: {source}")
        return {'valid': False, 'error': f'Cannot copy dangerous file type: {source}'}

    logging.info(f"Validated cp operation: {source} -> {dest}")
    return {'valid': True}

def _validate_mkdir_command(parts: List[str]) -> Dict[str, Any]:
    """Validate mkdir command with working directory restrictions."""

    if len(parts) < 2:
        return {'valid': False, 'error': 'mkdir requires directory name'}

    target_dir = parts[-1]  # Last argument

    if not _is_within_working_directory(target_dir):
        working_dir = _get_agent_working_directory()
        logging.warning(f"Blocked mkdir operation outside working directory. Target: {target_dir}, Working dir: {working_dir}")
        return {
            'valid': False,
            'error': f'mkdir target must be within working directory ({working_dir}): {target_dir}'
        }

    # Prevent creating problematic directory names
    dirname = os.path.basename(target_dir)
    if dirname.startswith('.') or dirname in ['tmp', 'temp', 'cache']:
        logging.warning(f"Blocked mkdir with reserved directory name: {dirname}")
        return {'valid': False, 'error': f'Cannot create directory with reserved name: {dirname}'}

    logging.info(f"Validated mkdir operation: {target_dir}")
    return {'valid': True}

def _is_dangerous_file(filepath: str) -> bool:
    """Check if file type is dangerous to copy."""
    if not os.path.exists(filepath):
        return False  # Let the command fail naturally

    # Check file extension
    dangerous_extensions = {'.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.jar'}
    _, ext = os.path.splitext(filepath.lower())
    if ext in dangerous_extensions:
        return True

    # Check if executable (on Unix-like systems)
    if os.access(filepath, os.X_OK) and not os.path.isdir(filepath):
        return True

    return False

def _parse_cp_arguments(parts: List[str]) -> Tuple[Optional[str], Optional[str]]:
    """Parse cp command arguments, handling flags."""
    source = None
    dest = None

    i = 1  # Skip executable
    while i < len(parts):
        part = parts[i]
        if part.startswith('-'):
            # Skip flags (like -r for recursive)
            i += 1
            continue
        elif source is None:
            source = part
        else:
            dest = part
            break
        i += 1

    return source, dest

def _validate_absolute_paths(command: str) -> Dict[str, Any]:
    """Validate that file paths in command are absolute."""
    try:
        parts = shlex.split(command)

        for part in parts[1:]:  # Skip the command itself
            if part.startswith('-'):  # Skip flags
                continue

            # Check if argument looks like a path
            if '/' in part or part in ['.', '..'] or not part.startswith('-'):
                # Try to identify path-like arguments
                path = pathlib.Path(part)
                if not path.is_absolute() and (path.exists() or '/' in part or part in ['.', '..']):
                    # This looks like a relative path
                    try:
                        suggested_path = str(path.resolve())
                        return {
                            'valid': False,
                            'error': f'Relative path "{part}" not allowed. Use absolute paths only.',
                            'suggestion': f'Use: {suggested_path}'
                        }
                    except Exception:
                        return {
                            'valid': False,
                            'error': f'Relative path "{part}" not allowed. Use absolute paths only.'
                        }

        return {'valid': True}

    except Exception as e:
        return {'valid': False, 'error': f'Absolute path validation error: {str(e)}'}

def _check_cantera_available() -> bool:
    """Check if Cantera library is available."""
    try:
        import cantera
        return True
    except ImportError:
        return False

def _extract_python_script_path(parts: List[str]) -> Optional[str]:
    """Extract Python script path from command arguments, or detect -c flag for inline code."""
    i = 1  # Skip the python/python3 command
    while i < len(parts):
        part = parts[i]
        if part == '-c':
            # Inline Python code follows -c flag
            return '__INLINE_PYTHON__'
        elif not part.startswith('-'):  # Skip other flags
            return part
        i += 1
    return None

def _validate_python_script(script_path: str) -> Dict[str, Any]:
    """Validate Python script for execution."""
    try:
        project_root = pathlib.Path(get_project_root())

        # For skills scripts, resolve relative to project root
        if script_path.startswith('skills/'):
            script_path_obj = (project_root / script_path).resolve()
        else:
            script_path_obj = pathlib.Path(script_path).resolve()

        # Check if script exists and is readable
        if not script_path_obj.exists():
            return {'valid': False, 'error': f'Python script not found: {script_path}'}

        if not script_path_obj.is_file():
            return {'valid': False, 'error': f'Path is not a file: {script_path}'}

        # Check if script is within project directory
        if not is_contained(script_path_obj, project_root):
            return {'valid': False, 'error': f'Python script must be within project directory: {script_path}'}

        # Check if this is a skill script (different validation rules)
        script_parts = script_path_obj.parts
        if 'skills' in script_parts:
            return _validate_skill_script(script_path_obj)

        # Standard validation for chemical calculation scripts
        return _validate_chemical_script(script_path_obj)

    except Exception as e:
        return {'valid': False, 'error': f'Script validation error: {str(e)}'}


def _validate_skill_script(script_path_obj: pathlib.Path) -> Dict[str, Any]:
    """Validate skill scripts with relaxed requirements."""
    try:
        # Read and validate script content
        try:
            with open(script_path_obj, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            return {'valid': False, 'error': f'Cannot read script: {str(e)}'}

        # Check for dangerous operations (stricter for skill scripts)
        dangerous_patterns = [
            'os.system(',
            'eval(',
            'exec(',
            '__import__(',
        ]

        # Allow controlled subprocess usage for PDF processing
        allowed_subprocess_patterns = [
            'subprocess.run(cmd',
            'subprocess.run([',
            'subprocess.run(',
        ]

        for pattern in dangerous_patterns:
            if pattern in content:
                return {'valid': False, 'error': f'Skill script contains dangerous operation: {pattern}'}

        # Check subprocess usage - allow if properly controlled
        if 'subprocess.' in content:
            has_allowed_subprocess = False
            for allowed_pattern in allowed_subprocess_patterns:
                if allowed_pattern in content:
                    has_allowed_subprocess = True
                    break

            if not has_allowed_subprocess:
                return {'valid': False, 'error': 'Skill script contains unrestricted subprocess usage'}

        # Allow file operations but restrict to project directory
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('with open(') or line.startswith('open('):
                # Check for absolute path requirements in file operations
                # Skill scripts should use absolute paths for safety
                if 'pathlib.Path' in content or 'os.path' in content:
                    # Allow if using path libraries (assumes proper validation)
                    continue
                else:
                    return {'valid': False, 'error': 'Skill scripts must use pathlib.Path or os.path for file operations'}

        return {'valid': True}

    except Exception as e:
        return {'valid': False, 'error': f'Skill script validation error: {str(e)}'}


def _validate_chemical_script(script_path_obj: pathlib.Path) -> Dict[str, Any]:
    """Validate chemical calculation scripts (original Cantera validation)."""
    try:
        # Check Cantera availability
        cantera_available = _check_cantera_available()
        if not cantera_available:
            return {'valid': False, 'error': 'Cantera library is not available. Please install Cantera (pip install cantera) for chemical calculations'}

        # Read and validate script content
        try:
            with open(script_path_obj, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            return {'valid': False, 'error': f'Cannot read script: {str(e)}'}

        # Check for Cantera imports
        has_cantera = False
        cantera_patterns = [
            'import cantera',
            'from cantera import',
            'import cantera as',
            'from cantera.',
        ]

        for pattern in cantera_patterns:
            if pattern in content:
                has_cantera = True
                break

        if not has_cantera:
            return {'valid': False, 'error': 'Script must import Cantera library for chemical calculations'}

        # Check for dangerous operations
        dangerous_patterns = [
            'os.system(',
            'subprocess.call(',
            'subprocess.run(',
            'subprocess.Popen(',
            'eval(',
            'exec(',
            '__import__(',
        ]

        for pattern in dangerous_patterns:
            if pattern in content:
                return {'valid': False, 'error': f'Script contains dangerous operation: {pattern}'}

        # Check for file write operations outside temp directory
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('with open(') or line.startswith('open('):
                # Simple check for file operations - could be enhanced with AST parsing
                if '/tmp/' not in line and 'tempfile' not in line:
                    # Allow writes to temp directory or using tempfile module
                    return {'valid': False, 'error': 'Script may contain file write operations outside temp directory'}

        # Check for chemical calculation patterns (basic validation)
        chemical_patterns = [
            'Solution(',
            'equilibrate(',
            'set_equivalence_ratio(',
            'get_equivalence_ratio(',
            'stoichiometric',
            'mole_fraction',
            'mass_fraction',
        ]

        has_chemical_calc = False
        for pattern in chemical_patterns:
            if pattern in content:
                has_chemical_calc = True
                break

        if not has_chemical_calc:
            return {'valid': False, 'error': 'Script does not appear to perform chemical calculations'}

        return {'valid': True}

    except Exception as e:
        return {'valid': False, 'error': f'Chemical script validation error: {str(e)}'}

def _validate_inline_python(code: str) -> Dict[str, Any]:
    """Validate inline Python code for Cantera chemical calculations."""
    try:
        # Check Cantera availability
        cantera_available = _check_cantera_available()
        if not cantera_available:
            return {'valid': False, 'error': 'Cantera library is not available. Please install Cantera (pip install cantera) for chemical calculations'}

        # Check for Cantera imports
        has_cantera = False
        cantera_patterns = [
            'import cantera',
            'from cantera import',
            'import cantera as',
            'from cantera.',
        ]

        for pattern in cantera_patterns:
            if pattern in code:
                has_cantera = True
                break

        if not has_cantera:
            return {'valid': False, 'error': 'Inline code must import Cantera library for chemical calculations'}

        # Check for dangerous operations
        dangerous_patterns = [
            'os.system(',
            'subprocess.call(',
            'subprocess.run(',
            'subprocess.Popen(',
            'eval(',
            'exec(',
            '__import__(',
            'open(',
            'with open(',
        ]

        for pattern in dangerous_patterns:
            if pattern in code:
                return {'valid': False, 'error': f'Inline code contains dangerous operation: {pattern}'}

        # Check for chemical calculation patterns (basic validation)
        chemical_patterns = [
            'Solution(',
            'equilibrate(',
            'set_equivalence_ratio(',
            'get_equivalence_ratio(',
            'stoichiometric',
            'mole_fraction',
            'mass_fraction',
        ]

        has_chemical_calc = False
        for pattern in chemical_patterns:
            if pattern in code:
                has_chemical_calc = True
                break

        if not has_chemical_calc:
            return {'valid': False, 'error': 'Inline code does not appear to perform chemical calculations'}

        # Check for absolute paths in Solution() calls (chemical mechanism files)
        import re
        solution_calls = re.findall(r'Solution\s*\(\s*["\']([^"\']+)["\']', code)
        for mechanism_file in solution_calls:
            if not mechanism_file.startswith('/'):
                return {'valid': False, 'error': f'Chemical mechanism file path must be absolute: "{mechanism_file}". Use full paths like "/path/to/mechanism.yaml"'}

        return {'valid': True}

    except Exception as e:
        return {'valid': False, 'error': f'Inline code validation error: {str(e)}'}