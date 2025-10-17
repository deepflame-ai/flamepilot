import pytest
import os
import tempfile
from src.agents.tools.list_tool import list

def test_list_basic_directory():
    """Test listing a basic directory."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create some test files and dirs
        os.makedirs(os.path.join(temp_dir, "subdir"))
        with open(os.path.join(temp_dir, "file1.txt"), 'w') as f:
            f.write("content")
        with open(os.path.join(temp_dir, "file2.py"), 'w') as f:
             f.write("print('hello')")

        result = list(temp_dir, [])

        assert result["status"] == "success"
        assert temp_dir in result["output"]
        assert "file1.txt" in result["output"]
        assert "file2.py" in result["output"]
        assert "subdir/" in result["output"]
        assert result["metadata"]["count"] > 0
        assert not result["metadata"]["truncated"]

def test_list_with_ignore():
    """Test listing with ignore patterns."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create files including ignored
        os.makedirs(os.path.join(temp_dir, "__pycache__"))
        with open(os.path.join(temp_dir, "file.txt"), 'w') as f:
            f.write("content")
        with open(os.path.join(temp_dir, "__pycache__", "cache.pyc"), 'w') as f:
             f.write("cache")

        result = list(temp_dir, [])

        assert result["status"] == "success"
        assert "file.txt" in result["output"]
        assert "__pycache__" not in result["output"]

def test_list_invalid_path():
    """Test listing an invalid path."""
    result = list("/nonexistent/path", [])

    assert result["status"] == "error"
    assert "not a directory" in result["error_message"]

def test_list_file_as_path():
    """Test listing a file instead of directory."""
    with tempfile.NamedTemporaryFile() as temp_file:
        result = list(temp_file.name, [])

        assert result["status"] == "error"
        assert "not a directory" in result["error_message"]

def test_list_with_custom_ignore():
    """Test listing with custom ignore patterns."""
    with tempfile.TemporaryDirectory() as temp_dir:
        os.makedirs(os.path.join(temp_dir, "temp"))
        with open(os.path.join(temp_dir, "file.txt"), 'w') as f:
            f.write("content")
        with open(os.path.join(temp_dir, "temp", "tempfile.txt"), 'w') as f:
            f.write("temp")

        result = list(temp_dir, ignore=["temp/"])

        assert result["status"] == "success"
        assert "file.txt" in result["output"]
        assert "temp" not in result["output"]

def test_list_truncated():
    """Test listing with truncation when over limit."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create many files to exceed limit
        for i in range(150):
            with open(os.path.join(temp_dir, f"file{i}.txt"), 'w') as f:
                 f.write("content")

        result = list(temp_dir, [])

        assert result["status"] == "success"
        assert result["metadata"]["truncated"] is True
        assert result["metadata"]["count"] == 100

def test_list_empty_directory():
    """Test listing an empty directory."""
    with tempfile.TemporaryDirectory() as temp_dir:
        result = list(temp_dir, [])

        assert result["status"] == "success"
        assert temp_dir in result["output"]
        assert result["metadata"]["count"] == 0

def test_list_relative_path():
    """Test listing with relative path."""
    # Use current directory
    result = list(".", [])

    assert result["status"] == "success"
    assert "src/" in result["output"] or "tests/" in result["output"]
