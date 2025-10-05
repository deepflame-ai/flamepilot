import os
import pathlib
import difflib
import py_compile
from typing import Dict, Any, Optional, List, Generator

# Similarity thresholds for block anchor fallback matching
SINGLE_CANDIDATE_SIMILARITY_THRESHOLD = 0.0
MULTIPLE_CANDIDATES_SIMILARITY_THRESHOLD = 0.3

def edit(filePath: str, oldString: str, newString: str, replaceAll: bool) -> Dict[str, Any]:
    """Edit file by performing exact string replacements.

    Args:
        filePath: The absolute path to the file to modify.
        oldString: The text to replace.
        newString: The text to replace it with (must be different from oldString).
        replaceAll: Replace all occurrences of oldString (true) or just the first occurrence (false).

    Returns:
        Dict containing status, output, and metadata.
    """
    try:
        if oldString == newString:
            return {
                'status': 'error',
                'error_message': 'oldString and newString must be different'
            }

        # Validate and resolve path
        full_path = pathlib.Path(filePath).resolve()
        if not full_path.is_file():
            return {
                'status': 'error',
                'error_message': f'File not found or is directory: {filePath}'
            }

        # Check if path is within project
        project_root = pathlib.Path.cwd()
        if not _is_contained(full_path, project_root):
            print(f"Warning: Editing file outside project directory: {full_path}")

        # Read file content
        with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()

        # Check if binary
        if _is_binary(content):
            return {
                'status': 'error',
                'error_message': f'Cannot edit binary file: {filePath}'
            }

        # Perform replacement
        new_content = _replace(content, oldString, newString, replaceAll)

        # Generate diff
        diff_lines = list(difflib.unified_diff(
            content.splitlines(keepends=True),
            new_content.splitlines(keepends=True),
            fromfile=str(full_path),
            tofile=str(full_path),
            lineterm=''
        ))
        diff_str = ''.join(diff_lines)

        # Write new content
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(new_content)

        # Try to compile if Python file
        if full_path.suffix == '.py':
            try:
                import py_compile
                py_compile.compile(str(full_path), doraise=True)
            except py_compile.PyCompileError as e:
                print(f"Warning: Syntax error after edit: {e}")

        return {
            'status': 'success',
            'output': f'Edited {filePath}',
            'metadata': {
                'diff': diff_str,
                'changed': content != new_content
            }
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Error editing file: {str(e)}'
        }

def _is_contained(target: pathlib.Path, container: pathlib.Path) -> bool:
    """Check if target path is within container path."""
    try:
        target.relative_to(container)
        return True
    except ValueError:
        return False

def _is_binary(content: str) -> bool:
    """Check if content is binary."""
    if len(content) == 0:
        return False

    # Count non-printable characters
    non_printable = 0
    for char in content:
        if char == '\x00':  # Null bytes indicate binary
            return True
        code = ord(char)
        if code < 9 or (code > 13 and code < 32):
            non_printable += 1

    # If >30% non-printable, consider binary
    return (non_printable / len(content)) > 0.3

def _replace(content: str, old_string: str, new_string: str, replace_all: bool) -> str:
    """Replace old_string with new_string using various replacers."""
    replacers = [
        SimpleReplacer,
        LineTrimmedReplacer,
        BlockAnchorReplacer,
        MultiOccurrenceReplacer,
    ]

    for replacer in replacers:
        matches = list(replacer(content, old_string))
        if matches:
            match = matches[0]
            count = content.count(match)
            if replace_all or count == 1:
                if replace_all:
                    return content.replace(match, new_string)
                else:
                    return content.replace(match, new_string, 1)
            else:
                raise ValueError("oldString found multiple times and requires more code context to uniquely identify the intended match")

    raise ValueError("oldString not found in content")

# Replacer types
Replacer = Generator[str, None, None]

def SimpleReplacer(content: str, find: str) -> Replacer:
    """Simple exact match replacer."""
    if find in content:
        yield find

def LineTrimmedReplacer(content: str, find: str) -> Replacer:
    """Replacer that trims lines for matching."""
    original_lines = content.split("\n")
    search_lines = find.split("\n")

    if search_lines[-1] == "":
        search_lines.pop()

    for i in range(len(original_lines) - len(search_lines) + 1):
        matches = True
        for j in range(len(search_lines)):
            if original_lines[i + j].strip() != search_lines[j].strip():
                matches = False
                break
        if matches:
            # Reconstruct the match with original whitespace
            match_lines = original_lines[i:i + len(search_lines)]
            yield "\n".join(match_lines)

def BlockAnchorReplacer(content: str, find: str) -> Replacer:
    """Replacer using block anchors with similarity."""
    original_lines = content.split("\n")
    search_lines = find.split("\n")

    if search_lines[-1] == "":
        search_lines.pop()

    if len(search_lines) < 3:
        return

    first_line_search = search_lines[0].strip()
    last_line_search = search_lines[-1].strip()
    search_block_size = len(search_lines)

    # Collect candidates
    candidates = []
    for i in range(len(original_lines)):
        if original_lines[i].strip() != first_line_search:
            continue
        for j in range(i + 2, len(original_lines)):
            if original_lines[j].strip() == last_line_search:
                candidates.append((i, j))
                break

    if not candidates:
        return

    if len(candidates) == 1:
        start_line, end_line = candidates[0]
        actual_block_size = end_line - start_line + 1
        lines_to_check = min(search_block_size - 2, actual_block_size - 2)
        similarity = 0.0
        if lines_to_check > 0:
            for j in range(1, search_block_size - 1):
                if j >= actual_block_size - 1:
                    break
                original_line = original_lines[start_line + j].strip()
                search_line = search_lines[j].strip()
                max_len = max(len(original_line), len(search_line))
                if max_len == 0:
                    continue
                distance = levenshtein(original_line, search_line)
                similarity += (1 - distance / max_len) / lines_to_check
        else:
            similarity = 1.0

        if similarity >= SINGLE_CANDIDATE_SIMILARITY_THRESHOLD:
            match_lines = original_lines[start_line:end_line + 1]
            yield "\n".join(match_lines)
        return

    # Multiple candidates
    best_match = None
    max_similarity = -1
    for start_line, end_line in candidates:
        actual_block_size = end_line - start_line + 1
        lines_to_check = min(search_block_size - 2, actual_block_size - 2)
        similarity = 0.0
        if lines_to_check > 0:
            for j in range(1, search_block_size - 1):
                if j >= actual_block_size - 1:
                    break
                original_line = original_lines[start_line + j].strip()
                search_line = search_lines[j].strip()
                max_len = max(len(original_line), len(search_line))
                if max_len == 0:
                    continue
                distance = levenshtein(original_line, search_line)
                similarity += 1 - distance / max_len
            similarity /= lines_to_check
        else:
            similarity = 1.0

        if similarity > max_similarity:
            max_similarity = similarity
            best_match = (start_line, end_line)

    if max_similarity >= MULTIPLE_CANDIDATES_SIMILARITY_THRESHOLD and best_match:
        start_line, end_line = best_match
        match_lines = original_lines[start_line:end_line + 1]
        yield "\n".join(match_lines)

def MultiOccurrenceReplacer(content: str, find: str) -> Replacer:
    """Replacer that yields all exact matches."""
    start_index = 0
    while True:
        index = content.find(find, start_index)
        if index == -1:
            break
        yield find
        start_index = index + len(find)

def levenshtein(a: str, b: str) -> int:
    """Levenshtein distance."""
    if not a:
        return len(b)
    if not b:
        return len(a)
    matrix = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        matrix[i][0] = i
    for j in range(len(b) + 1):
        matrix[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            matrix[i][j] = min(
                matrix[i - 1][j] + 1,
                matrix[i][j - 1] + 1,
                matrix[i - 1][j - 1] + cost
            )
    return matrix[len(a)][len(b)]
