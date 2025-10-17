import pytest
import os
import tempfile
from src.agents.tools.edit_tool import edit

def test_edit_basic_replacement():
    """Test basic string replacement."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("Hello world\nThis is a test")
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="world", new_string="universe", replace_all=False)

        assert result["status"] == "success"
        assert result["metadata"]["changed"] is True
        assert "@@ -1,2 +1,2 @@" in result["metadata"]["diff"]

        with open(temp_file, 'r') as f:
            content = f.read()
        assert "Hello universe" in content
        assert "This is a test" in content

    finally:
        os.unlink(temp_file)

def test_edit_replace_all():
    """Test replacing all occurrences."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("test test test")
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="test", new_string="example", replace_all=True)

        assert result["status"] == "success"
        assert result["metadata"]["changed"] is True

        with open(temp_file, 'r') as f:
            content = f.read()
        assert content == "example example example"

    finally:
        os.unlink(temp_file)

def test_edit_not_found():
    """Test when oldString is not found."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("Hello world")
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="notfound", new_string="replacement", replace_all=False)

        assert result["status"] == "error"
        assert "not found" in result["error_message"]

    finally:
        os.unlink(temp_file)

def test_edit_multiple_matches_without_replace_all():
    """Test multiple matches without replaceAll."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("test\nother test\nmore test")
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="test", new_string="example", replace_all=False)

        assert result["status"] == "error"
        assert "multiple times" in result["error_message"]

    finally:
        os.unlink(temp_file)

def test_edit_empty_old_string():
    """Test that empty oldString is rejected."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("content")
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="", new_string="new", replace_all=False)
        assert result["status"] == "error"
        assert "empty" in result["error_message"]
    finally:
        os.unlink(temp_file)

def test_edit_whitespace_old_string():
    """Test that whitespace-only oldString is rejected."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("content")
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="   ", new_string="new", replace_all=False)
        assert result["status"] == "error"
        assert "empty" in result["error_message"]
    finally:
        os.unlink(temp_file)

def test_edit_same_strings():
    """Test when oldString and newString are the same."""
    result = edit(file_path="/tmp/nonexistent", old_string="same", new_string="same", replace_all=False)

    assert result["status"] == "error"
    assert "must be different" in result["error_message"]

def test_edit_file_not_found():
    """Test editing a non-existent file."""
    result = edit(file_path="/nonexistent/file.txt", old_string="old", new_string="new", replace_all=False)

    assert result["status"] == "error"
    assert "not found" in result["error_message"]

def test_edit_binary_file():
    """Test editing a binary file is rejected."""
    with tempfile.NamedTemporaryFile(mode='wb', delete=False) as f:
        f.write(b'\x00\x01\x02\x03binary')
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="old", new_string="new", replace_all=False)

        assert result["status"] == "error"
        assert "binary file" in result["error_message"]

    finally:
        os.unlink(temp_file)

def test_edit_python_file_syntax_check():
    """Test that Python files are syntax checked after edit."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write("print('hello')")
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="hello", new_string="world", replace_all=False)

        assert result["status"] == "success"

        with open(temp_file, 'r') as f:
            content = f.read()
        assert "print('world')" == content

    finally:
        os.unlink(temp_file)

def test_edit_line_trimmed_replacement():
    """Test line trimmed replacement."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("  hello  \n  world  ")
        temp_file = f.name

    try:
        result = edit(file_path=temp_file, old_string="hello\nworld", new_string="hi\nthere", replace_all=False)

        assert result["status"] == "success"

        with open(temp_file, 'r') as f:
            content = f.read()
        assert "hi\nthere" == content

    finally:
        os.unlink(temp_file)

def test_edit_block_anchor_replacement():
    """Test block anchor replacement with context."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("def func():\n    x = 1\n    y = 2\n    return x\n\ndef other():\n    pass")
        temp_file = f.name

    try:
        # Replace the middle part using anchors
        old_block = "def func():\n    x = 1\n    y = 2\n    return x"
        new_block = "def func():\n    a = 1\n    b = 2\n    return a"
        result = edit(file_path=temp_file, old_string=old_block, new_string=new_block, replace_all=False)

        assert result["status"] == "success"

        with open(temp_file, 'r') as f:
            content = f.read()
        assert "a = 1" in content
        assert "b = 2" in content

    finally:
        os.unlink(temp_file)
