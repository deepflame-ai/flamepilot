import os
import pathlib
from typing import Dict, Any, Optional, List
import mimetypes
import json

DEFAULT_READ_LIMIT = 2000
MAX_LINE_LENGTH = 2000

def read(filePath: str, offset: int, limit: int, skip_headers: bool) -> Dict[str, Any]:
    """Read a TEXT file from the local filesystem with security and formatting.

    CRITICAL: NEVER use this tool for PDF files, image files (jpg/png), or binary files.
    For PDFs: Convert to markdown first using paper_analysis_tool workflow.
    For images: Use appropriate image processing tools.

    Args:
        filePath: The path to the TEXT file to read (must be absolute path)
        offset: The line number to start reading from (0-based)
        limit: The number of lines to read
        skip_headers: Skip OpenFOAM-style copyright headers if detected

    Returns:
        Dict containing file content with metadata
    """
    try:
        # Validate and resolve file path
        filepath = _resolve_and_validate_path(filePath)

        # Check if file exists
        if not os.path.exists(filepath):
            suggestions = _get_file_suggestions(filepath)
            error_msg = f"File not found: {filepath}"
            if suggestions:
                error_msg += f"\n\nDid you mean one of these?\n" + "\n".join(suggestions)
            return {
                'status': 'error',
                'error_message': error_msg,
                'filePath': filePath
            }

        # Check if it's an image file
        image_type = _is_image_file(filepath)
        if image_type:
            return {
                'status': 'error',
                'error_message': f'This is an image file of type: {image_type}\nUse a different tool to process images',
                'filePath': filePath
            }

        # Check if it's a binary file
        if _is_binary_file(filepath):
            return {
                'status': 'error',
                'error_message': f'Cannot read binary file: {filepath}',
                'filePath': filePath
            }

        # Read and process the file
        result = _read_file_content(filepath, offset, limit, skip_headers)

        return {
            'status': 'success',
            'title': os.path.basename(filepath),
            'output': result['output'],
            'metadata': {
                'preview': result['preview'],
                'total_lines': result['total_lines'],
                'lines_read': result['lines_read'],
                'has_more': result['has_more'],
                'headers_skipped': result.get('headers_skipped', 0),
                'encoding': result.get('encoding', 'none')
            }
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Error reading file: {str(e)}',
            'filePath': filePath
        }

def _resolve_and_validate_path(filePath: str) -> str:
    """Resolve path to absolute."""
    # Convert to absolute path
    if not os.path.isabs(filePath):
        filePath = os.path.abspath(filePath)

    # Log external path access for security awareness
    project_root = _get_project_root()
    if not _is_path_contained(filePath, project_root):
        print(f"\n   Warning: Accessing file outside project directory: {filePath}")

    return filePath

def _get_project_root() -> str:
    """Get the project root directory."""
    return os.getcwd()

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

def _get_file_suggestions(filepath: str) -> List[str]:
    """Get file suggestions when file is not found."""
    try:
        directory = os.path.dirname(filepath)
        basename = os.path.basename(filepath)

        if not os.path.exists(directory):
            return []

        entries = os.listdir(directory)
        suggestions = []

        # Get basename without extension for better matching
        name_without_ext = os.path.splitext(basename)[0].lower()

        # Find entries with similar names
        for entry in entries:
            if entry == basename:
                continue  # Skip exact match

            entry_name = os.path.splitext(entry)[0].lower()

            # Check for common substrings of at least 3 characters
            common_substrings = _find_common_substrings(name_without_ext, entry_name, min_length=3)
            if common_substrings:
                suggestions.append(entry)

        # Sort by similarity (number of common substrings, then alphabetically)
        suggestions.sort(key=lambda x: (-len(_find_common_substrings(name_without_ext, os.path.splitext(x)[0].lower(), 3)), x))

        return suggestions[:3]  # Limit to 3 suggestions

    except Exception:
        return []

def _find_common_substrings(str1: str, str2: str, min_length: int = 3) -> List[str]:
    """Find common substrings between two strings."""
    common = []
    len1, len2 = len(str1), len(str2)

    for i in range(len1):
        for j in range(min_length, len1 - i + 1):
            substr = str1[i:i+j]
            if substr in str2 and substr not in common:
                common.append(substr)

    return common

def _is_image_file(filepath: str) -> Optional[str]:
    """Check if file is an image and return type."""
    ext = pathlib.Path(filepath).suffix.lower()

    image_types = {
        '.jpg': 'JPEG',
        '.jpeg': 'JPEG',
        '.png': 'PNG',
        '.gif': 'GIF',
        '.bmp': 'BMP',
        '.webp': 'WebP'
    }

    return image_types.get(ext)

def _detect_openfoam_header(lines: List[str]) -> int:
    """Detect and return number of lines to skip for OpenFOAM copyright headers.

    Returns the number of header lines to skip, or 0 if no header detected.
    """
    if len(lines) < 5:
        return 0

    # Check for OpenFOAM copyright header pattern
    # Look for the characteristic header structure
    header_indicators = [
        'OpenFOAM: The Open Source CFD Toolbox',
        'Website:  https://openfoam.org',
        '/*---------------------------------------------------------------------------*\\',
        '\\*---------------------------------------------------------------------------*/'
    ]

    lines_to_check = min(20, len(lines))  # Check first 20 lines max
    found_indicators = 0

    for i, line in enumerate(lines[:lines_to_check]):
        line = line.strip()

        # Check if line contains any header indicator
        for indicator in header_indicators:
            if indicator in line:
                found_indicators += 1
                break

        # If we find the closing pattern, we've likely found a complete header
        if '\\*---------------------------------------------------------------------------*/' in line or '---------------------------------------------------------------------------*/' in line:
            # Count lines until we find some actual code (non-comment, non-empty)
            skip_count = i + 1

            # Look for additional comment blocks that might be part of the header
            while skip_count < len(lines) and skip_count < lines_to_check:
                next_line = lines[skip_count].strip()
                if next_line.startswith('//') or next_line.startswith('/*') or not next_line:
                    skip_count += 1
                else:
                    break

            # Only skip if we found at least 2 header indicators (conservative approach)
            if found_indicators >= 2:
                return skip_count

    return 0

def _is_binary_file(filepath: str) -> bool:
    """Check if file is binary."""
    ext = pathlib.Path(filepath).suffix.lower()

    # Known binary extensions
    binary_extensions = {
        '.zip', '.tar', '.gz', '.exe', '.dll', '.so', '.class', '.jar', '.war',
        '.7z', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.odt', '.ods',
        '.odp', '.bin', '.dat', '.obj', '.o', '.a', '.lib', '.wasm', '.pyc', '.pyo'
    }

    if ext in binary_extensions:
        return True

    # Content-based detection
    try:
        with open(filepath, 'rb') as f:
            # Read first 4KB
            data = f.read(4096)
            if len(data) == 0:
                return False

            # Count non-printable characters
            non_printable = 0
            for byte in data:
                if byte == 0:  # Null bytes indicate binary
                    return True
                if byte < 9 or (byte > 13 and byte < 32):
                    non_printable += 1

            # If >30% non-printable, consider binary
            return (non_printable / len(data)) > 0.3

    except Exception:
        return True  # If we can't read it, assume binary

def _read_file_content(filepath: str, offset: int, limit: int, skip_headers: bool) -> Dict[str, Any]:
    """Read file content with pagination and formatting."""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        lines = f.readlines()

    total_lines = len(lines)
    headers_skipped = 0

    # Skip OpenFOAM headers if requested
    if skip_headers:
        headers_skipped = _detect_openfoam_header(lines)
        # Adjust offset to account for skipped headers
        effective_offset = max(0, offset + headers_skipped)
    else:
        effective_offset = offset

    # Apply offset and limit
    start_line = max(0, effective_offset)
    end_line = min(total_lines, start_line + limit)

    selected_lines = lines[start_line:end_line]

    # Format lines with line numbers
    formatted_lines = []
    for i, line in enumerate(selected_lines):
        line_num = start_line + i + 1
        # Truncate long lines
        if len(line) > MAX_LINE_LENGTH:
            line = line[:MAX_LINE_LENGTH] + "..."
        # Remove trailing newline for formatting
        line = line.rstrip('\n')
        formatted_lines.append(f"{line_num:05d}| {line}")

    content = "<file>\n" + "\n".join(formatted_lines)

    # Add continuation hint if there are more lines
    has_more = end_line < total_lines
    if has_more:
        content += f"\n\n(File has more lines. Use 'offset' parameter to read beyond line {end_line})"

    content += "\n</file>"

    # Create preview (first 20 lines)
    preview_lines = selected_lines[:20]
    preview = "\n".join(line.rstrip('\n') for line in preview_lines)

    return {
        'output': json.dumps(content),  # JSON-encode to handle quotes and special chars safely
        'preview': preview,
        'total_lines': total_lines,
        'lines_read': len(selected_lines),
        'has_more': has_more,
        'headers_skipped': headers_skipped,
        'encoding': 'json'  # Indicate content is JSON-encoded
    }