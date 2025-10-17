import os
import pathlib
from typing import Dict, Any, Optional, List
import fnmatch

IGNORE_PATTERNS = [
    "node_modules/",
    "__pycache__/",
    ".git/",
    "dist/",
    "build/",
    "target/",
    "vendor/",
    "bin/",
    "obj/",
    ".idea/",
    ".vscode/",
    ".zig-cache/",
    "zig-out",
    ".coverage",
    "coverage/",
    "vendor/",
    "tmp/",
    "temp/",
    ".cache/",
    "cache/",
    "logs/",
    ".venv/",
    "venv/",
    "env/",
]

LIMIT = 100
MAX_DEPTH = 3

def list(path: str, ignore: List[str]) -> Dict[str, Any]:
    """List files and directories in a given path with tree structure.

    Args:
        path: The absolute path to the directory to list
        ignore: List of glob patterns to ignore

    Returns:
        Dict containing status, output, and metadata.
    """
    try:
        # Validate and resolve path
        full_path = pathlib.Path(path).resolve()
        if not full_path.is_dir():
            return {
                'status': 'error',
                'error_message': f'Path is not a directory: {path}'
            }

        # Warn if accessing outside project
        project_root = pathlib.Path.cwd()
        if not _is_contained(full_path, project_root):
            print(f"\n   Warning: Accessing directory outside project directory: {full_path}")

        # Prepare ignore patterns
        all_ignores = IGNORE_PATTERNS + ignore

        # Get filtered items (limit applied later in rendering)
        items = _get_filtered_items(full_path, all_ignores, MAX_DEPTH)

        # Limit total items
        truncated = len(items) > LIMIT
        items = items[:LIMIT]

        # Build tree output
        output = f"{full_path}/\n" + _render_tree(full_path, items, 0, MAX_DEPTH)

        return {
            'status': 'success',
            'output': output,
            'metadata': {
                'count': len(items),
                'truncated': truncated
            }
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Error listing directory: {str(e)}'
        }

def _is_contained(target: pathlib.Path, container: pathlib.Path) -> bool:
    """Check if target path is within container path."""
    try:
        target.relative_to(container)
        return True
    except ValueError:
        return False

def _get_filtered_items(root: pathlib.Path, ignores: List[str], max_depth: int, current_depth: int = 0) -> List[pathlib.Path]:
    """Recursively get filtered items up to max_depth."""
    if current_depth > max_depth:
        return []

    items = []
    try:
        for p in root.iterdir():
            # Check if matches ignore patterns
            should_ignore = any(
                fnmatch.fnmatch(p.name, pat.rstrip('/')) or
                (p.is_dir() and fnmatch.fnmatch(p.name + '/', pat))
                for pat in ignores
            )
            if should_ignore:
                continue

            items.append(p)
            if p.is_dir():
                items.extend(_get_filtered_items(p, ignores, max_depth, current_depth + 1))
    except PermissionError:
        pass  # Skip inaccessible directories

    return items

def _render_tree(root: pathlib.Path, all_items: List[pathlib.Path], depth: int, max_depth: int) -> str:
    """Render tree structure from collected items."""
    if depth > max_depth:
        return ""

    indent = "  " * depth
    output = ""

    if depth > 0:
        output += f"{indent}{root.name}/\n"

    child_indent = "  " * (depth + 1)

    # Get children of current root from all_items
    children = [p for p in all_items if p.parent == root]
    children.sort(key=lambda p: (not p.is_dir(), p.name))  # Dirs first, then alphabetical

    for child in children:
        if child.is_dir():
            output += _render_tree(child, all_items, depth + 1, max_depth)
        else:
            output += f"{child_indent}{child.name}\n"

    return output
