import os
import subprocess
import re
from typing import Dict, Any, Optional, List
from pathlib import Path
import time

DEFAULT_MATCH_LIMIT = 100

def grep(pattern: str, path: str, include: str, recursive: bool) -> Dict[str, Any]:
    """Fast content search tool that works with any codebase size.

    Args:
        pattern: The regex pattern to search for in file contents
        path: The directory to search in
        include: File pattern to include in the search (e.g. "*.py", "*.{py,md}")
        recursive: Whether to search recursively (default: True)

    Returns:
        Dict containing search results with metadata
    """
    try:
        # Set default value for recursive if not provided
        recursive = recursive if recursive is not None else True

        # Validate pattern
        if not pattern or not pattern.strip():
            return {
                'status': 'error',
                'error_message': 'Pattern is required and cannot be empty',
                'pattern': pattern
            }

        # Validate and resolve search path
        search_path = _resolve_and_validate_path(path)

        # Check if ripgrep is available, otherwise use Python fallback
        if _is_ripgrep_available():
            return _grep_with_ripgrep(pattern, search_path, include, recursive)
        else:
            return _grep_with_python(pattern, search_path, include, recursive)

    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Error during grep search: {str(e)}',
            'pattern': pattern
        }

def _resolve_and_validate_path(path: str) -> str:
    """Resolve the search path."""
    if not path or not path.strip():
        return os.getcwd()

    # Convert to absolute path
    if not os.path.isabs(path):
        path = os.path.abspath(path)

    # Log external path access for security awareness
    project_root = os.getcwd()
    if not _is_path_contained(path, project_root):
        print(f"\n   Warning: Searching outside project directory: {path}")

    return path

def _is_path_contained(target_path: str, container_path: str) -> bool:
    """Check if target_path is within container_path."""
    try:
        target = os.path.abspath(target_path)
        container = os.path.abspath(container_path)

        # Get relative path from container to target
        rel_path = os.path.relpath(target, container)

        # If relative path starts with '..', it's outside the container
        return not rel_path.startswith('..')

    except Exception:
        return False

def _is_ripgrep_available() -> bool:
    """Check if ripgrep is available on the system."""
    try:
        subprocess.run(['rg', '--version'], capture_output=True, check=True, timeout=5)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return False

def _grep_with_ripgrep(pattern: str, search_path: str, include: str, recursive: bool = True) -> Dict[str, Any]:
    """Perform grep search using ripgrep."""
    try:
        # Build ripgrep command
        cmd = ['rg', '-n', '--no-heading', pattern]

        if not recursive:
            cmd.append('--max-depth=1')

        if include and include.strip():
            # Handle multiple patterns (e.g., "*.{py,md}")
            if '{' in include and '}' in include:
                # Split comma-separated patterns within braces
                base_pattern = include
                cmd.extend(['--glob', base_pattern])
            else:
                cmd.extend(['--glob', include])

        cmd.append(search_path)

        # Execute ripgrep
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,  # 30 second timeout
            cwd=os.getcwd()
        )

        if result.returncode == 1:
            # No matches found
            return {
                'status': 'success',
                'title': pattern,
                'metadata': {'matches': 0, 'truncated': False},
                'output': 'No matches found'
            }

        if result.returncode != 0:
            # Error occurred
            error_msg = result.stderr.strip() or f'ripgrep exited with code {result.returncode}'
            return {
                'status': 'error',
                'error_message': f'ripgrep error: {error_msg}',
                'pattern': pattern
            }

        # Parse results
        return _parse_ripgrep_output(result.stdout, pattern)

    except subprocess.TimeoutExpired:
        return {
            'status': 'error',
            'error_message': 'Search timed out after 30 seconds',
            'pattern': pattern
        }
    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Error executing ripgrep: {str(e)}',
            'pattern': pattern
        }

def _parse_ripgrep_output(output: str, pattern: str) -> Dict[str, Any]:
    """Parse ripgrep output and format results."""
    lines = output.strip().split('\n')
    matches = []

    for line in lines:
        if not line.strip():
            continue

        # ripgrep format: file:line:content
        parts = line.split(':', 2)
        if len(parts) < 3:
            continue

        file_path, line_num_str, line_text = parts

        try:
            line_num = int(line_num_str)
        except ValueError:
            continue

        # Get file modification time
        try:
            mod_time = os.path.getmtime(file_path)
        except OSError:
            mod_time = 0

        matches.append({
            'path': file_path,
            'mod_time': mod_time,
            'line_num': line_num,
            'line_text': line_text
        })

    # Sort by modification time (newest first)
    matches.sort(key=lambda x: x['mod_time'], reverse=True)

    # Limit results
    truncated = len(matches) > DEFAULT_MATCH_LIMIT
    final_matches = matches[:DEFAULT_MATCH_LIMIT] if truncated else matches

    if not final_matches:
        return {
            'status': 'success',
            'title': pattern,
            'metadata': {'matches': 0, 'truncated': False},
            'output': 'No matches found'
        }

    # Format output
    output_lines = [f'Found {len(final_matches)} matches']

    current_file = ""
    for match in final_matches:
        if current_file != match['path']:
            if current_file != "":
                output_lines.append("")
            current_file = match['path']
            output_lines.append(f'{match["path"]}:')

        output_lines.append(f'  Line {match["line_num"]}: {match["line_text"]}')

    if truncated:
        output_lines.append("")
        output_lines.append("(Results are truncated. Consider using a more specific path or pattern.)")

    return {
        'status': 'success',
        'title': pattern,
        'metadata': {
            'matches': len(final_matches),
            'truncated': truncated
        },
        'output': '\n'.join(output_lines)
    }

def _grep_with_python(pattern: str, search_path: str, include: str, recursive: bool = True) -> Dict[str, Any]:
    """Fallback grep implementation using Python's re module."""
    try:
        # Compile regex pattern
        try:
            regex = re.compile(pattern)
        except re.error as e:
            return {
                'status': 'error',
                'error_message': f'Invalid regex pattern: {str(e)}',
                'pattern': pattern
            }

        # Get files to search
        files_to_search = _get_files_to_search(search_path, include, recursive)

        matches = []
        for file_path in files_to_search:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()

                for line_num, line in enumerate(lines, 1):
                    if regex.search(line):
                        try:
                            mod_time = os.path.getmtime(file_path)
                        except OSError:
                            mod_time = 0

                        matches.append({
                            'path': file_path,
                            'mod_time': mod_time,
                            'line_num': line_num,
                            'line_text': line.rstrip('\n')
                        })

            except (OSError, UnicodeDecodeError):
                # Skip files that can't be read
                continue

        # Sort by modification time (newest first)
        matches.sort(key=lambda x: x['mod_time'], reverse=True)

        # Limit results
        truncated = len(matches) > DEFAULT_MATCH_LIMIT
        final_matches = matches[:DEFAULT_MATCH_LIMIT] if truncated else matches

        if not final_matches:
            return {
                'status': 'success',
                'title': pattern,
                'metadata': {'matches': 0, 'truncated': False},
                'output': 'No matches found'
            }

        # Format output
        output_lines = [f'Found {len(final_matches)} matches']

        current_file = ""
        for match in final_matches:
            if current_file != match['path']:
                if current_file != "":
                    output_lines.append("")
                current_file = match['path']
                output_lines.append(f'{match["path"]}:')

            output_lines.append(f'  Line {match["line_num"]}: {match["line_text"]}')

        if truncated:
            output_lines.append("")
            output_lines.append("(Results are truncated. Consider using a more specific path or pattern.)")

        return {
            'status': 'success',
            'title': pattern,
            'metadata': {
                'matches': len(final_matches),
                'truncated': truncated
            },
            'output': '\n'.join(output_lines)
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Error during Python grep search: {str(e)}',
            'pattern': pattern
        }

def _parse_include_pattern(include: str) -> List[str]:
    """Parse include pattern into list of glob patterns."""
    if not include:
        return []

    # Handle patterns like "*.{py,md}" -> ["*.py", "*.md"]
    if '{' in include and '}' in include:
        try:
            # Extract the part within braces
            start = include.find('{')
            end = include.find('}', start)
            if start != -1 and end != -1:
                prefix = include[:start]
                suffix = include[end + 1:]
                extensions = include[start + 1:end].split(',')
                return [f"{prefix}{ext.strip()}{suffix}" for ext in extensions]
        except:
            pass

    # Handle comma-separated patterns
    if ',' in include:
        return [pattern.strip() for pattern in include.split(',')]

    # Single pattern
    return [include]

def _get_files_to_search(search_path: str, include: str, recursive: bool = True) -> List[str]:
    """Get list of files to search based on include pattern."""
    if include and include.strip():
        # Parse include pattern
        patterns = _parse_include_pattern(include)
    else:
        # Default: include common text files
        patterns = ['*.py', '*.md', '*.txt', '*.json', '*.yaml', '*.yml', '*.toml', '*.ini', '*.cfg']

    files = []
    for pattern in patterns:
        try:
            if recursive:
                # Recursive glob
                files.extend(Path(search_path).rglob(pattern))
            else:
                # Non-recursive glob
                files.extend(Path(search_path).glob(pattern))
        except Exception:
            # Skip invalid patterns
            continue

    # Convert to strings and remove duplicates
    return list(set(str(f) for f in files if f.is_file()))