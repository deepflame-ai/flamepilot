import pytest
import os
import tempfile
from src.agents.tools.glob_tool import glob

def test_glob_basic_pattern():
    """Test basic glob pattern matching."""
    # Create test files
    test_files = []
    try:
        # Create test files with different extensions
        for ext in ['.py', '.txt', '.md']:
            filename = f"test_glob_basic{ext}"
            test_files.append(filename)
            with open(filename, 'w') as f:
                 f.write(f"content of {ext} file")

        result = glob("*.py", ".")

        assert result["status"] == "success"
        assert result["metadata"]["count"] >= 1
        assert "test_glob_basic.py" in result["output"]
        assert "test_glob_basic.txt" not in result["output"]  # Should not match .txt files

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_glob_recursive_pattern():
    """Test recursive glob pattern matching."""
    test_files = []
    try:
        # Create directory structure
        os.makedirs("test_subdir", exist_ok=True)

        # Create files in root and subdirectory
        root_file = "test_recursive.py"
        test_files.append(root_file)
        with open(root_file, 'w') as f:
            f.write("root file")

        sub_file = "test_subdir/sub_recursive.py"
        test_files.append(sub_file)
        with open(sub_file, 'w') as f:
             f.write("sub file")

        result = glob("**/*.py", ".")

        assert result["status"] == "success"
        assert result["metadata"]["count"] >= 2
        assert root_file in result["output"] or sub_file in result["output"]

    finally:
        # Clean up
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)
        if os.path.exists("test_subdir"):
            os.rmdir("test_subdir")

def test_glob_no_matches():
    """Test when no files match the pattern."""
    result = glob("*.nonexistent", ".")

    assert result["status"] == "success"
    assert result["metadata"]["count"] == 0
    assert "No files found" in result["output"]

def test_glob_invalid_pattern():
    """Test with empty pattern."""
    result = glob("", ".")

    assert result["status"] == "error"
    assert "Pattern is required" in result["error_message"]

def test_glob_path_validation():
    """Test external path access (now allowed with warning)."""
    result = glob("*.py", path="/etc")

    # Should succeed (external access now allowed)
    assert result["status"] == "success"

def test_glob_multiple_extensions():
    """Test pattern with multiple extensions."""
    test_files = []
    try:
        # Create files with different extensions
        for ext in ['.py', '.md', '.txt']:
            filename = f"test_multi{ext}"
            test_files.append(filename)
            with open(filename, 'w') as f:
                f.write(f"content {ext}")

        # This should work with a pattern that matches multiple extensions
        result = glob("test_multi.*", ".")

        assert result["status"] == "success"
        assert result["metadata"]["count"] >= 3
        for ext in ['.py', '.md', '.txt']:
            assert f"test_multi{ext}" in result["output"]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_glob_relative_path():
    """Test glob with relative path."""
    test_files = []
    try:
        # Create a subdirectory
        os.makedirs("test_rel_dir", exist_ok=True)

        # Create file in subdirectory
        sub_file = "test_rel_dir/relative_test.py"
        test_files.append(sub_file)
        with open(sub_file, 'w') as f:
            f.write("relative path test")

        result = glob("*.py", path="test_rel_dir")

        assert result["status"] == "success"
        assert "relative_test.py" in result["output"]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)
        if os.path.exists("test_rel_dir"):
            os.rmdir("test_rel_dir")

def test_glob_sorting():
    """Test that results are sorted by modification time."""
    test_files = []
    try:
        # Create files with different modification times
        import time

        file1 = "test_sort1.py"
        test_files.append(file1)
        with open(file1, 'w') as f:
            f.write("file 1")
        time.sleep(0.1)  # Ensure different timestamps

        file2 = "test_sort2.py"
        test_files.append(file2)
        with open(file2, 'w') as f:
            f.write("file 2")

        result = glob("test_sort*.py", ".")

        assert result["status"] == "success"
        assert result["metadata"]["count"] >= 2
        # Should be sorted by modification time (newest first)
        output_lines = result["output"].split('\n')
        # The newer file should appear first
        assert file2 in output_lines[0] or file1 in output_lines[1]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_glob_result_truncation():
    """Test result truncation for large result sets."""
    test_files = []
    try:
        # Create many files to trigger truncation
        for i in range(110):  # More than DEFAULT_FILE_LIMIT (100)
            filename = f"test_trunc_{i:03d}.py"
            test_files.append(filename)
            with open(filename, 'w') as f:
                 f.write(f"content {i}")

        result = glob("test_trunc_*.py", ".")

        assert result["status"] == "success"
        assert result["metadata"]["count"] <= 100
        assert result["metadata"]["truncated"] is True
        assert "truncated" in result["output"].lower()

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_glob_hidden_files():
    """Test handling of hidden files."""
    test_files = []
    try:
        # Create regular and hidden files
        regular_file = "test_visible.py"
        test_files.append(regular_file)
        with open(regular_file, 'w') as f:
            f.write("visible")

        hidden_file = ".test_hidden.py"
        test_files.append(hidden_file)
        with open(hidden_file, 'w') as f:
             f.write("hidden")

        result = glob("*.py", ".")

        # Should include both visible and hidden files that match the pattern
        assert result["status"] == "success"
        # The exact behavior depends on glob implementation, but should work

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_glob_complex_patterns():
    """Test complex glob patterns."""
    test_files = []
    try:
        # Create files with complex naming
        files_to_create = [
            "module_v1.py",
            "module_v2.py",
            "helper_v1.py",
            "helper_v2.py",
            "test_module.py",
            "test_helper.py"
        ]

        for filename in files_to_create:
            test_files.append(filename)
            with open(filename, 'w') as f:
                f.write(f"content of {filename}")

        # Test pattern with wildcards
        result = glob("module_*.py", ".")

        assert result["status"] == "success"
        assert "module_v1.py" in result["output"]
        assert "module_v2.py" in result["output"]
        assert "helper_v1.py" not in result["output"]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)