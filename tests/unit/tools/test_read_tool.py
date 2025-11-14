import pytest
import os
import tempfile
import json
from src.agents.tools.read_tool import read

def test_read_basic_file():
    """Test reading a basic text file."""
    # Create a test file in current directory
    test_file = "test_read_basic.txt"
    try:
        with open(test_file, 'w') as f:
            f.write("Line 1\nLine 2\nLine 3\n")

        result = read(os.path.abspath(test_file), 0, 2000, skip_headers=False)

        assert result["status"] == "success"
        # Decode JSON-encoded content for testing
        decoded_output = json.loads(result["output"])
        assert "Line 1" in decoded_output
        assert "Line 2" in decoded_output
        assert "Line 3" in decoded_output
        assert result["title"] == test_file
        assert "<file>" in decoded_output
        assert "</file>" in decoded_output

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_file_with_offset():
    """Test reading a file with offset."""
    test_file = "test_read_offset.txt"
    try:
        with open(test_file, 'w') as f:
            content = "\n".join(f"Line {i}" for i in range(1, 11))
            f.write(content)

        result = read(os.path.abspath(test_file), offset=5, limit=3, skip_headers=False)

        assert result["status"] == "success"
        # Decode JSON-encoded content for testing
        decoded_output = json.loads(result["output"])
        assert "Line 6" in decoded_output
        assert "Line 7" in decoded_output
        assert "Line 8" in decoded_output
        assert "Line 5" not in decoded_output  # Should not contain offset line

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_file_not_found():
    """Test reading a non-existent file."""
    result = read(os.path.abspath("nonexistent_file_in_project.txt"), 0, 2000, skip_headers=False)

    assert result["status"] == "error"
    assert "File not found" in result["error_message"]

def test_read_file_not_found_with_suggestions():
    """Test reading a non-existent file with suggestions."""
    # Create some test files in project directory
    test1 = "test_suggest1.txt"
    test2 = "test_suggest2.txt"
    try:
        with open(test1, 'w') as f:
            f.write("content1")
        with open(test2, 'w') as f:
            f.write("content2")

        # Try to read a file that doesn't exist but has similar names
        fake_file = os.path.abspath("test_suggest3.txt")
        result = read(fake_file, 0, 2000, skip_headers=False)

        assert result["status"] == "error"
        assert "File not found" in result["error_message"]
        # Should suggest similar files
        assert "Did you mean" in result["error_message"] or test1 in result["error_message"]

    finally:
        for f in [test1, test2]:
            if os.path.exists(f):
                os.unlink(f)

def test_read_binary_file():
    """Test reading a binary file is rejected."""
    # Create a binary file
    test_file = "test_binary.pyc"
    try:
        with open(test_file, 'wb') as f:
            f.write(b'\x00\x01\x02\x03')

        result = read(os.path.abspath(test_file), 0, 2000, skip_headers=False)

        assert result["status"] == "error"
        assert "Cannot read binary file" in result["error_message"]

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_image_file():
    """Test reading an image file is rejected."""
    # Create a fake image file
    test_file = "test_image.jpg"
    try:
        with open(test_file, 'wb') as f:
            f.write(b'fake image content')

        result = read(os.path.abspath(test_file), 0, 2000, skip_headers=False)

        assert result["status"] == "error"
        assert "image file" in result["error_message"]

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_empty_file():
    """Test reading an empty file."""
    test_file = "test_empty.txt"
    try:
        with open(test_file, 'w') as f:
            pass  # Empty file

        result = read(os.path.abspath(test_file), 0, 2000, skip_headers=False)

        assert result["status"] == "success"
        assert "<file>" in result["output"]
        assert "</file>" in result["output"]

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_large_file_truncation():
    """Test that very long lines are truncated."""
    test_file = "test_large.txt"
    try:
        with open(test_file, 'w') as f:
            # Create a line longer than MAX_LINE_LENGTH
            long_line = "x" * 2500
            f.write(long_line)

        result = read(os.path.abspath(test_file), 0, 2000, skip_headers=False)

        assert result["status"] == "success"
        assert "..." in result["output"]  # Should be truncated
        assert len(result["output"]) < 3000  # Should not be too long

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_file_outside_project():
    """Test that reading files outside project directory is allowed (with warning)."""
    result = read("/etc/passwd", 0, 2000, skip_headers=False)

    # Should succeed (external access now allowed)
    assert result["status"] == "success"

def test_read_relative_path():
    """Test reading with relative path gets resolved."""
    # Create a file in current directory
    test_file = "test_relative.txt"
    try:
        with open(test_file, 'w') as f:
            f.write("test content")

        result = read(test_file, 0, 2000, skip_headers=False)

        assert result["status"] == "success"
        assert "test content" in result["output"]

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_pagination():
    """Test pagination with has_more indicator."""
    test_file = "test_pagination.txt"
    try:
        with open(test_file, 'w') as f:
            content = "\n".join(f"Line {i}" for i in range(1, 101))  # 100 lines
            f.write(content)

        result = read(os.path.abspath(test_file), offset=0, limit=50, skip_headers=False)

        assert result["status"] == "success"
        assert result["metadata"]["has_more"] is True
        assert "File has more lines" in result["output"]
        assert result["metadata"]["total_lines"] == 100
        assert result["metadata"]["lines_read"] == 50

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_skip_openfoam_headers():
    """Test skipping OpenFOAM-style copyright headers."""
    test_file = "test_openfoam_header.C"
    try:
        # Create a file with OpenFOAM-style header
        openfoam_header = """/*---------------------------------------------------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  8
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/

#include "fvCFD.H"

int main(int argc, char *argv[])
{
    return 0;
}
"""

        with open(test_file, 'w') as f:
            f.write(openfoam_header)

        # Test without skipping headers
        result_no_skip = read(os.path.abspath(test_file), 0, 50, skip_headers=False)
        assert result_no_skip["status"] == "success"
        assert "OpenFOAM" in result_no_skip["output"]
        assert result_no_skip["metadata"]["headers_skipped"] == 0

        # Test with skipping headers
        result_skip = read(os.path.abspath(test_file), 0, 50, skip_headers=True)
        assert result_skip["status"] == "success"
        # Should skip the header lines and start from the #include
        assert "#include" in result_skip["output"]
        assert result_skip["metadata"]["headers_skipped"] > 0

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)

def test_read_skip_headers_no_header():
    """Test skip_headers on file without OpenFOAM header."""
    test_file = "test_no_header.txt"
    try:
        content = """#include <iostream>

int main() {
    std::cout << "Hello World" << std::endl;
    return 0;
}
"""

        with open(test_file, 'w') as f:
            f.write(content)

        result = read(os.path.abspath(test_file), 0, 50, skip_headers=True)
        assert result["status"] == "success"
        assert "#include" in result["output"]
        assert result["metadata"]["headers_skipped"] == 0  # No header to skip

    finally:
        if os.path.exists(test_file):
            os.unlink(test_file)