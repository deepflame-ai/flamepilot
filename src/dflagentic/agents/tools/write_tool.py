import os
import pathlib
import difflib
import py_compile
from typing import Dict, Any

from dflagentic.agent_types.common import is_contained

def write(filePath: str, content: str) -> Dict[str, Any]:
    """Write content to a file, overwriting if it exists.

    Automatically creates parent directories if they don't exist.

    Args:
        filePath: The absolute path to the file to write (must be absolute, not relative).
        content: The content to write to the file.

    Returns:
        Dict containing status, output, and metadata.
    """
    try:
        # Validate and resolve path
        full_path = pathlib.Path(filePath).resolve()

        # Check if path is within project
        project_root = pathlib.Path.cwd()
        if not is_contained(full_path, project_root):
            print("\n   Warning: Writing file outside project directory: {}".format(full_path))

        # Create parent directories if they don't exist
        full_path.parent.mkdir(parents=True, exist_ok=True)

        # Check if file exists
        exists = full_path.is_file()

        # Generate diff for new content
        if exists:
            # Read existing content for diff
            try:
                with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
                    old_content = f.read()
                diff_lines = list(difflib.unified_diff(
                    old_content.splitlines(keepends=True),
                    content.splitlines(keepends=True),
                    fromfile=str(full_path),
                    tofile=str(full_path),
                    lineterm=''
                ))
            except Exception:
                # If can't read old content, create diff from empty
                diff_lines = list(difflib.unified_diff(
                    [],
                    content.splitlines(keepends=True),
                    fromfile=str(full_path),
                    tofile=str(full_path),
                    lineterm=''
                ))
        else:
            # New file diff
            diff_lines = list(difflib.unified_diff(
                [],
                content.splitlines(keepends=True),
                fromfile=str(full_path),
                tofile=str(full_path),
                lineterm=''
            ))

        diff_str = ''.join(diff_lines)

        # Write content
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)

        # Try to compile if Python file
        if full_path.suffix == '.py':
            try:
                py_compile.compile(str(full_path), doraise=True)
            except py_compile.PyCompileError as e:
                print(f"\n   Warning: Syntax error after write: {e}")

        return {
            'status': 'success',
            'output': '{} {}'.format("Overwrote" if exists else "Created", filePath),
            'metadata': {
                'diff': diff_str,
                'exists': exists,
                'filepath': str(full_path)
            }
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_message': 'Error writing file: {}'.format(str(e))
        }

