import os
from typing import Dict, Any, Optional, List
from pathlib import Path

DEFAULT_FILE_LIMIT = 100

def glob(pattern: str, path: str) -> Dict[str, Any]:
    """Fast file pattern matching tool that works with any codebase size.

    Args:
        pattern: The glob pattern to match files against
        path: The directory to search in

    Returns:
        Dict containing matching file paths with metadata
    """
    try:
        # Validate pattern
        if not pattern or not pattern.strip():
            return {
                'status': 'error',
                'error_message': 'Pattern is required and cannot be empty',
                'pattern': pattern
            }

        # Validate and resolve search path
        search_path = _resolve_and_validate_path(path)

        # Find files matching the pattern
        files = _find_files_with_pattern(search_path, pattern)

        # Sort by modification time (newest first)
        files.sort(key=lambda x: x['mtime'], reverse=True)

        # Limit results
        truncated = len(files) > DEFAULT_FILE_LIMIT
        final_files = files[:DEFAULT_FILE_LIMIT] if truncated else files

        # Format output
        output_lines = []
        if not final_files:
            output_lines.append("No files found")
        else:
            output_lines.extend(file_info['path'] for file_info in final_files)
            if truncated:
                output_lines.append("")
                output_lines.append("(Results are truncated. Consider using a more specific path or pattern.)")

        return {
            'status': 'success',
            'title': os.path.basename(search_path) or search_path,
            'metadata': {
                'count': len(final_files),
                'truncated': truncated
            },
            'output': '\n'.join(output_lines)
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Error during glob search: {str(e)}',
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

def _find_files_with_pattern(search_path: str, pattern: str) -> List[Dict[str, Any]]:
    """Find files matching the glob pattern."""
    files = []

    try:
        search_dir = Path(search_path)

        # Use rglob for recursive patterns, glob for non-recursive
        if '**' in pattern:
            matches = search_dir.rglob(pattern)
        else:
            matches = search_dir.glob(pattern)

        for match in matches:
            if match.is_file():
                try:
                    mtime = os.path.getmtime(str(match))
                except OSError:
                    mtime = 0

                files.append({
                    'path': str(match),
                    'mtime': mtime
                })

    except Exception:
        # Return empty list on error
        pass

    return files