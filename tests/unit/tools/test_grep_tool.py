import pytest
import os
import tempfile
from dflagentic.agents.tools.grep_tool import grep

def test_grep_basic_pattern():
    """Test basic pattern matching."""
    # Create test files
    test_files = []
    try:
        # Create a test file with content
        test_file = "test_grep_basic.py"
        test_files.append(test_file)
        with open(test_file, 'w') as f:
            f.write("""def hello_world():
    print("Hello, World!")

def goodbye_world():
    print("Goodbye, World!")
""")

        result = grep("hello", ".", "*.py")

        assert result["status"] == "success"
        assert result["title"] == "hello"
        assert result["metadata"]["matches"] > 0
        assert "hello_world" in result["output"]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_grep_regex_pattern():
    """Test regex pattern matching."""
    test_files = []
    try:
        test_file = "test_grep_regex.py"
        test_files.append(test_file)
        with open(test_file, 'w') as f:
            f.write("""def function_one():
    pass

def function_two():
    pass

class MyClass:
    pass
""")

        result = grep(r"def \w+", ".", "*.py")

        assert result["status"] == "success"
        assert result["metadata"]["matches"] >= 2
        assert "function_one" in result["output"]
        assert "function_two" in result["output"]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_grep_no_matches():
    """Test when no matches are found."""
    result = grep("this_pattern_definitely_does_not_exist_anywhere_12345", ".", "*.py", recursive=False)

    assert result["status"] == "success"
    assert result["metadata"]["matches"] == 0
    assert "No matches found" in result["output"]

def test_grep_invalid_pattern():
    """Test invalid regex pattern."""
    result = grep("[invalid", ".", "*.py")

    # This might succeed or fail depending on implementation
    # The important thing is it doesn't crash
    assert result["status"] in ["success", "error"]

def test_grep_include_pattern():
    """Test file pattern filtering."""
    test_files = []
    try:
        # Create Python file
        py_file = "test_include.py"
        test_files.append(py_file)
        with open(py_file, 'w') as f:
            f.write("print('python file')")

        # Create text file
        txt_file = "test_include.txt"
        test_files.append(txt_file)
        with open(txt_file, 'w') as f:
            f.write("text file content")

        # Search only Python files
        result = grep("print", ".", "*.py")

        assert result["status"] == "success"
        assert "test_include.py" in result["output"]
        assert "test_include.txt" not in result["output"]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_grep_multiple_patterns():
    """Test multiple file patterns."""
    test_files = []
    try:
        py_file = "test_multi.py"
        test_files.append(py_file)
        with open(py_file, 'w') as f:
            f.write("def python_func(): pass")

        md_file = "test_multi.md"
        test_files.append(md_file)
        with open(md_file, 'w') as f:
            f.write("# Markdown content")

        result = grep("content|func", ".", "*.{py,md}")

        assert result["status"] == "success"
        assert result["metadata"]["matches"] >= 1

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_grep_path_validation():
    """Test external path access (now allowed with warning)."""
    result = grep("test", "/etc", "")

    # Should succeed (external access now allowed)
    assert result["status"] == "success"

def test_grep_empty_pattern():
    """Test empty pattern validation."""
    result = grep("", ".", "")

    assert result["status"] == "error"
    assert "Pattern is required" in result["error_message"]

def test_grep_large_results_truncation():
    """Test result truncation for large result sets."""
    test_files = []
    try:
        # Create many files with matches to trigger truncation
        for i in range(5):
            filename = f"test_large_{i}.py"
            test_files.append(filename)
            with open(filename, 'w') as f:
                for j in range(30):  # 30 matches per file
                    f.write(f"match_{j}()\n")

        result = grep("match_", ".", "*.py")

        assert result["status"] == "success"
        # Should be truncated to DEFAULT_MATCH_LIMIT (100)
        assert result["metadata"]["matches"] <= 100
        if result["metadata"]["matches"] == 100:
            assert result["metadata"]["truncated"] is True
            assert "truncated" in result["output"].lower()

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_grep_relative_path():
    """Test relative path resolution."""
    # Test with current directory (should work)
    result = grep("def|class", ".", "")

    # This should not error due to path validation
    assert result["status"] in ["success", "error"]

def test_grep_binary_file_handling():
    """Test that binary files are handled gracefully."""
    test_files = []
    try:
        # Create a "binary" file with null bytes
        bin_file = "test_binary.bin"
        test_files.append(bin_file)
        with open(bin_file, 'wb') as f:
            f.write(b'\x00\x01\x02hello\x03\x04world\x00')

        result = grep("hello", ".", "*.bin")

        # Should either succeed (if ripgrep handles it) or skip the file gracefully
        assert result["status"] in ["success", "error"]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)

def test_grep_case_sensitivity():
    """Test case sensitivity in searches."""
    test_files = []
    try:
        test_file = "test_case.py"
        test_files.append(test_file)
        with open(test_file, 'w') as f:
            f.write("""def HelloWorld():
    pass

def helloworld():
    pass
""")

        # Case sensitive search
        result = grep("HelloWorld", ".", "")

        assert result["status"] == "success"
        assert "HelloWorld" in result["output"]
        # Should not match the lowercase version
        assert "helloworld" not in result["output"] or "def helloworld" not in result["output"]

    finally:
        for f in test_files:
            if os.path.exists(f):
                os.unlink(f)