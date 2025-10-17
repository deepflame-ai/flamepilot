import os
import pathlib
import difflib
import py_compile
import re
from typing import Dict, Any, Optional, List, Generator

# Similarity thresholds for block anchor fallback matching
SINGLE_CANDIDATE_SIMILARITY_THRESHOLD = 0.0
MULTIPLE_CANDIDATES_SIMILARITY_THRESHOLD = 0.3

def edit(file_path: str, old_string: str, new_string: str, replace_all: bool) -> Dict[str, Any]:
    """Edit file by performing exact string replacements.

    Args:
        file_path: The absolute path to the file to modify.
        old_string: The text to replace.
        new_string: The text to replace it with (must be different from old_string).
        replace_all: Replace all occurrences of old_string (true) or just the first occurrence (false).

    Returns:
        Dict containing status, output, and metadata.
    """
    try:
        if old_string == new_string:
            return {
                'status': 'error',
                'error_message': 'old_string and new_string must be different'
            }

        # Validate and resolve path
        full_path = pathlib.Path(file_path).resolve()
        if not full_path.is_file():
            return {
                'status': 'error',
                'error_message': 'File not found or is directory: {}'.format(file_path)
            }

        # Check if path is within project
        project_root = pathlib.Path.cwd()
        if not _is_contained(full_path, project_root):
            print("\n   Warning: Editing file outside project directory: {}".format(full_path))

        # Reject empty old_string - use write tool for file creation
        if not old_string.strip():
            return {
                'status': 'error',
                'error_message': 'old_string cannot be empty or whitespace-only. Use write tool for file creation.'
            }

        # Read file content for normal edit operations
        with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()

        # Check if binary
        if _is_binary(content):
            return {
                'status': 'error',
                'error_message': 'Cannot edit binary file: {}'.format(file_path)
            }

        # Perform replacement
        new_content = _replace(content, old_string, new_string, replace_all)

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
                print("\n   Warning: Syntax error after edit: {}".format(e))

        return {
            'status': 'success',
            'output': 'Edited {}'.format(file_path),
            'metadata': {
                'diff': diff_str,
                'changed': content != new_content
            }
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_message': 'Error editing file: {}'.format(str(e))
        }

def _is_contained(target, container):
    """Check if target path is within container path."""
    try:
        target.relative_to(container)
        return True
    except ValueError:
        return False

def _is_binary(content):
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

def _replace(content, old_string, new_string, replace_all):
    """Replace old_string with new_string using various replacers."""
    replacers = [
        SimpleReplacer,
        LineTrimmedReplacer,
        BlockAnchorReplacer,
        WhitespaceNormalizedReplacer,
        IndentationFlexibleReplacer,
        EscapeNormalizedReplacer,
        TrimmedBoundaryReplacer,
        ContextAwareReplacer,
        MultiOccurrenceReplacer,
    ]

    not_found = True

    for replacer in replacers:
        for search in replacer(content, old_string):
            index = content.find(search)
            if index == -1:
                continue
            not_found = False
            if replace_all:
                return content.replace(search, new_string)
            last_index = content.rfind(search)
            if index != last_index:
                continue
            return content[:index] + new_string + content[index + len(search):]

    if not_found:
        raise ValueError("oldString not found in content")
    raise ValueError("oldString found multiple times and requires more code context to uniquely identify the intended match")

# Replacer types
# Replacer type definition removed for compatibility

def levenshtein(a, b):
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

def SimpleReplacer(content, find):
    """Simple exact match replacer."""
    if find in content:
        yield find

def LineTrimmedReplacer(content, find):
    """Replacer that trims lines for matching."""
    original_lines = content.split("\n")
    search_lines = find.split("\n")

    if search_lines and search_lines[-1] == "":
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

def BlockAnchorReplacer(content, find):
    """Replacer using block anchors with similarity."""
    original_lines = content.split("\n")
    search_lines = find.split("\n")

    if search_lines and search_lines[-1] == "":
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

def WhitespaceNormalizedReplacer(content, find):
    """Replacer that normalizes all whitespace for matching."""
    def normalize_whitespace(text):
        return re.sub(r'\s+', ' ', text).strip()

    normalized_find = normalize_whitespace(find)

    # Handle single line matches
    lines = content.split("\n")
    for i in range(len(lines)):
        line = lines[i]
        if normalize_whitespace(line) == normalized_find:
            yield line
        else:
            # Check for substring matches
            normalized_line = normalize_whitespace(line)
            if normalized_line.find(normalized_find) != -1:
                # Find the actual substring that matches
                words = find.strip().split()
                if words:
                    pattern = r'\s+'.join(re.escape(word) for word in words)
                    try:
                        regex = re.compile(pattern)
                        match = regex.search(line)
                        if match:
                            yield match.group(0)
                    except re.error:
                        pass

    # Handle multi-line matches
    find_lines = find.split("\n")
    if len(find_lines) > 1:
        for i in range(len(lines) - len(find_lines) + 1):
            block = lines[i:i + len(find_lines)]
            if normalize_whitespace('\n'.join(block)) == normalized_find:
                yield '\n'.join(block)

def IndentationFlexibleReplacer(content, find):
    """Replacer that ignores consistent indentation differences."""
    def remove_indentation(text):
        lines = text.split("\n")
        non_empty_lines = [line for line in lines if line.strip()]
        if not non_empty_lines:
            return text

        min_indent = min(len(line) - len(line.lstrip()) for line in non_empty_lines)
        return '\n'.join(line[min_indent:] if line.strip() else line for line in lines)

    normalized_find = remove_indentation(find)
    content_lines = content.split("\n")
    find_lines = find.split("\n")

    for i in range(len(content_lines) - len(find_lines) + 1):
        block = content_lines[i:i + len(find_lines)]
        if remove_indentation('\n'.join(block)) == normalized_find:
            yield '\n'.join(block)

def EscapeNormalizedReplacer(content, find):
    """Replacer that handles escaped characters."""
    def unescape_string(text):
        return re.sub(r'\\(n|t|r|\'|\"|`|\\\\|\n|\$)', lambda m: {
            'n': '\n', 't': '\t', 'r': '\r', "'": "'", '"': '"', '`': '`', '\\': '\\', '\n': '\n', '$': '$'
        }.get(m.group(1), m.group(0)), text)

    unescaped_find = unescape_string(find)

    # Try direct match
    if unescaped_find in content:
        yield unescaped_find

    # Try finding escaped versions
    lines = content.split("\n")
    find_lines = unescaped_find.split("\n")

    for i in range(len(lines) - len(find_lines) + 1):
        block = lines[i:i + len(find_lines)]
        unescaped_block = unescape_string('\n'.join(block))

        if unescaped_block == unescaped_find:
            yield '\n'.join(block)

def TrimmedBoundaryReplacer(content, find):
    """Replacer that matches trimmed content boundaries."""
    trimmed_find = find.strip()

    if trimmed_find == find:
        return

    # Try to find the trimmed version
    if trimmed_find in content:
        yield trimmed_find

    # Try finding blocks where trimmed content matches
    lines = content.split("\n")
    find_lines = find.split("\n")

    for i in range(len(lines) - len(find_lines) + 1):
        block = lines[i:i + len(find_lines)]

        if '\n'.join(block).strip() == trimmed_find:
            yield '\n'.join(block)

def ContextAwareReplacer(content, find):
    """Replacer that uses context similarity for multi-line blocks."""
    find_lines = find.split("\n")
    if len(find_lines) < 3:
        return

    # Remove trailing empty line if present
    if find_lines and find_lines[-1] == "":
        find_lines.pop()

    content_lines = content.split("\n")

    # Extract first and last lines as context anchors
    first_line = find_lines[0].strip()
    last_line = find_lines[-1].strip()

    # Find blocks that start and end with the context anchors
    for i in range(len(content_lines)):
        if content_lines[i].strip() != first_line:
            continue

        # Look for the matching last line
        for j in range(i + 2, len(content_lines)):
            if content_lines[j].strip() == last_line:
                # Found a potential context block
                block_lines = content_lines[i:j + 1]
                block = '\n'.join(block_lines)

                # Check similarity
                if len(block_lines) == len(find_lines):
                    matching_lines = 0
                    total_non_empty = 0

                    for k in range(1, len(block_lines) - 1):
                        block_line = block_lines[k].strip()
                        find_line = find_lines[k].strip()

                        if block_line or find_line:
                            total_non_empty += 1
                            if block_line == find_line:
                                matching_lines += 1

                    if total_non_empty == 0 or matching_lines / total_non_empty >= 0.5:
                        yield block
                        break
            break

def MultiOccurrenceReplacer(content, find):
    """Replacer that yields all exact matches."""
    start_index = 0
    while True:
        index = content.find(find, start_index)
        if index == -1:
            break
        yield find
        start_index = index + len(find)
