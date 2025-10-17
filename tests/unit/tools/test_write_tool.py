import pytest
import os
import tempfile
from src.agents.tools.write_tool import write

def test_write_new_file():
    """Test writing to a new file."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        temp_file = f.name

    # Remove the file so we can test creating it
    os.unlink(temp_file)

    try:
        result = write(temp_file, "Hello world\nThis is a test")

        assert result["status"] == "success"
        assert "Created" in result["output"]
        assert result["metadata"]["exists"] is False
        assert "@@" in result["metadata"]["diff"]

        with open(temp_file, 'r') as f:
            content = f.read()
        assert content == "Hello world\nThis is a test"

    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)

def test_write_overwrite_existing():
    """Test overwriting an existing file."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("Old content")
        temp_file = f.name

    try:
        result = write(temp_file, "New content")

        assert result["status"] == "success"
        assert "Overwrote" in result["output"]
        assert result["metadata"]["exists"] is True

        with open(temp_file, 'r') as f:
            content = f.read()
        assert content == "New content"

    finally:
        os.unlink(temp_file)

def test_write_python_file_syntax_check():
    """Test that Python files are syntax checked after write."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        temp_file = f.name

    # Remove the file
    os.unlink(temp_file)

    try:
        result = write(temp_file, "print('hello world')")

        assert result["status"] == "success"

        with open(temp_file, 'r') as f:
            content = f.read()
        assert content == "print('hello world')"

    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)

def test_write_invalid_path():
    """Test writing to an invalid path."""
    result = write("/invalid/path/file.txt", "content")

    assert result["status"] == "error"
    assert "Error writing file" in result["error_message"]